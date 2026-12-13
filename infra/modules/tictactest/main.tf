terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

data "aws_caller_identity" "current" {}

data "aws_vpc" "default" {
  default = true
}

data "aws_subnets" "default" {
  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.default.id]
  }
  filter {
    name   = "default-for-az"
    values = ["true"]
  }
}

data "aws_ami" "al2023" {
  count       = var.settings.ami_id == null ? 1 : 0
  most_recent = true
  owners      = ["amazon"]
  filter {
    name   = "name"
    values = ["al2023-ami-2023.*-x86_64"]
  }
  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

data "aws_iam_instance_profile" "lab" {
  name = var.settings.instance_profile
}

locals {
  name         = "${var.settings.project}-${var.environment}"
  prefix       = coalesce(var.settings.legacy_prefix, local.name)
  is_prod      = var.environment == "prod"
  ssh          = !local.is_prod && var.settings.ssh_cidr != null
  ip_tls       = var.settings.console_hostname == "" && var.settings.public_ip_tls
  tls          = var.settings.console_hostname != "" || local.ip_tls
  console_host = coalesce(var.settings.console_hostname, aws_eip.console.public_ip)
  frontend_url = local.tls ? "https://${data.aws_s3_bucket.frontend.bucket_regional_domain_name}/index.html" : "http://${aws_s3_bucket_website_configuration.frontend.website_endpoint}/"
  console_url  = "${local.tls ? "https" : "http"}://${local.console_host}/"
  bootstrap = templatefile("${path.module}/bootstrap.sh.tftpl", {
    address         = local.tls ? "https://${local.console_host}" : ":80"
    ip_tls          = local.ip_tls
    frontend_origin = regex("^https?://[^/]+", local.frontend_url)
    ttyd_sha256     = var.settings.ttyd_sha256
    caddy_sha256    = var.settings.caddy_sha256
    environment     = var.environment
  })
}

resource "aws_key_pair" "ssh" {
  count           = local.ssh ? 1 : 0
  key_name_prefix = "${local.prefix}-"
  public_key      = trimspace(file(pathexpand(var.settings.ssh_public_key_path)))
}

resource "aws_security_group" "server" {
  name_prefix = "${local.prefix}-"
  description = var.settings.legacy_prefix != null ? "TicTacTest IaC: SSH from the developer address" : "TicTacTest web console"
  vpc_id      = data.aws_vpc.default.id
  tags        = { Name = local.name }
}

resource "aws_vpc_security_group_ingress_rule" "ssh" {
  count             = local.ssh ? 1 : 0
  security_group_id = aws_security_group.server.id
  description       = "SSH from the current developer IPv4 only"
  cidr_ipv4         = var.settings.ssh_cidr
  ip_protocol       = "tcp"
  from_port         = 22
  to_port           = 22
}

resource "aws_vpc_security_group_ingress_rule" "web" {
  for_each          = local.tls ? toset(["80", "443"]) : toset(["80"])
  security_group_id = aws_security_group.server.id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "tcp"
  from_port         = tonumber(each.value)
  to_port           = tonumber(each.value)
}

resource "aws_vpc_security_group_egress_rule" "outbound" {
  security_group_id = aws_security_group.server.id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "-1"
}

resource "aws_instance" "server" {
  ami                         = var.settings.ami_id != null ? var.settings.ami_id : data.aws_ami.al2023[0].id
  instance_type               = var.settings.instance_type
  subnet_id                   = var.settings.subnet_id != null ? var.settings.subnet_id : sort(data.aws_subnets.default.ids)[0]
  associate_public_ip_address = true
  key_name                    = local.ssh ? aws_key_pair.ssh[0].key_name : null
  iam_instance_profile        = data.aws_iam_instance_profile.lab.name
  vpc_security_group_ids      = [aws_security_group.server.id]
  disable_api_termination     = local.is_prod
  user_data                   = var.settings.bootstrap_on_launch ? local.bootstrap : null
  user_data_replace_on_change = false

  metadata_options {
    http_tokens = "required"
  }
  root_block_device {
    volume_size           = 8
    volume_type           = "gp3"
    encrypted             = true
    delete_on_termination = true
  }
  tags = { Name = local.name }

  lifecycle {
    precondition {
      condition     = !local.is_prod || (local.tls && var.settings.ssh_cidr == null && var.settings.legacy_prefix == null)
      error_message = "Prod needs a console DNS hostname or public_ip_tls and must not have SSH or legacy resources."
    }
  }
}

resource "aws_eip" "console" {
  domain = "vpc"
  tags   = { Name = local.name }
}

resource "aws_eip_association" "console" {
  instance_id   = aws_instance.server.id
  allocation_id = aws_eip.console.id
}

removed {
  from = aws_s3_bucket.frontend
  lifecycle {
    destroy = false
  }
}

data "aws_s3_bucket" "frontend" {
  bucket = "${local.name}-${data.aws_caller_identity.current.account_id}-site"
  lifecycle {
    postcondition {
      condition     = self.bucket_region == var.settings.aws_region
      error_message = "The frontend bucket must be in the deployment region."
    }
  }
}

resource "aws_s3_bucket_public_access_block" "frontend" {
  bucket                  = data.aws_s3_bucket.frontend.id
  block_public_acls       = true
  ignore_public_acls      = true
  block_public_policy     = false
  restrict_public_buckets = false
}

resource "aws_s3_bucket_website_configuration" "frontend" {
  bucket = data.aws_s3_bucket.frontend.id
  index_document {
    suffix = "index.html"
  }
}

resource "aws_s3_bucket_versioning" "frontend" {
  bucket = data.aws_s3_bucket.frontend.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_policy" "frontend" {
  bucket = data.aws_s3_bucket.frontend.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [merge({
      Effect    = "Allow"
      Principal = "*"
      Action    = "s3:GetObject"
      Resource = [for key in ["index.html", "config.js", "version.json", "site/*"] :
      "${data.aws_s3_bucket.frontend.arn}/${key}"]
    }, local.tls ? { Condition = { Bool = { "aws:SecureTransport" = "true" } } } : {})]
  })
  depends_on = [aws_s3_bucket_public_access_block.frontend]
}

resource "aws_s3_object" "launcher" {
  bucket        = data.aws_s3_bucket.frontend.id
  key           = "index.html"
  content       = file("${path.module}/launcher.html")
  content_type  = "text/html; charset=utf-8"
  cache_control = "no-store"
}

resource "aws_s3_object" "config" {
  bucket        = data.aws_s3_bucket.frontend.id
  key           = "config.js"
  content       = "window.TICTACTEST_CONFIG = ${jsonencode({ environment = var.environment, consoleUrl = local.console_url, banner = local.is_prod ? "" : "STAGING" })};\n"
  content_type  = "application/javascript; charset=utf-8"
  cache_control = "no-store"
}

removed {
  from = aws_s3_bucket.deployment
  lifecycle {
    destroy = false
  }
}

data "aws_s3_bucket" "deployment" {
  bucket = "${local.name}-${data.aws_caller_identity.current.account_id}-delivery"
  lifecycle {
    postcondition {
      condition     = self.bucket_region == var.settings.aws_region
      error_message = "The delivery bucket must be in the deployment region."
    }
  }
}

resource "aws_s3_bucket_public_access_block" "deployment" {
  bucket                  = data.aws_s3_bucket.deployment.id
  block_public_acls       = true
  ignore_public_acls      = true
  block_public_policy     = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_versioning" "deployment" {
  bucket = data.aws_s3_bucket.deployment.id
  versioning_configuration {
    status = "Enabled"
  }
}
