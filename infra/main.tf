# Zugangsdaten kommen aus der lokalen AWS-Sitzung, nicht aus dieser Datei.
provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project   = var.project_name
      ManagedBy = "OpenTofu"
      Purpose   = "Module-324-IaC"
    }
  }
}

# Der Grundlagenauftrag verwendet die bestehende Standard-VPC des Labs.
# data liest vorhandene Infrastruktur; resource würde neue Infrastruktur verwalten.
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

# AWS veröffentlicht diese Images für jede Region unter anderen AMI-IDs.
data "aws_ami" "amazon_linux" {
  count       = var.ami_id == null ? 1 : 0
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

  filter {
    name   = "root-device-type"
    values = ["ebs"]
  }
}

# OpenTofu registriert nur den Public Key. Der Private Key wird nicht eingelesen
# und wird somit auch nicht durch einen TLS-Provider in den State geschrieben.
resource "aws_key_pair" "ssh" {
  key_name_prefix = "${var.project_name}-"
  public_key      = trimspace(file(pathexpand(var.ssh_public_key_path)))
}

resource "aws_security_group" "server" {
  name_prefix = "${var.project_name}-"
  description = "TicTacTest IaC: SSH from the developer address"
  vpc_id      = data.aws_vpc.default.id
}

resource "aws_vpc_security_group_ingress_rule" "ssh" {
  security_group_id = aws_security_group.server.id
  description       = "SSH from the current developer IPv4 only"
  cidr_ipv4         = var.ssh_cidr
  ip_protocol       = "tcp"
  from_port         = 22
  to_port           = 22
}

# Ausgehender Verkehr bleibt für spätere Paket- und Container-Downloads erlaubt.
# Eingehende Web-Ports werden erst im nächsten Auftrag ergänzt.
resource "aws_vpc_security_group_egress_rule" "outbound" {
  security_group_id = aws_security_group.server.id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "-1"
}

resource "aws_instance" "server" {
  ami                         = var.ami_id != null ? var.ami_id : data.aws_ami.amazon_linux[0].id
  instance_type               = var.instance_type
  subnet_id                   = sort(data.aws_subnets.default.ids)[0]
  associate_public_ip_address = true
  key_name                    = aws_key_pair.ssh.key_name
  vpc_security_group_ids      = [aws_security_group.server.id]

  # Zugriff auf Instanz-Metadaten nur mit dem neueren Token-Verfahren IMDSv2.
  metadata_options {
    http_tokens = "required"
  }

  root_block_device {
    volume_size           = 8
    volume_type           = "gp3"
    encrypted             = true
    delete_on_termination = true
  }

  tags = {
    Name = var.project_name
  }

  lifecycle {
    precondition {
      condition     = length(data.aws_subnets.default.ids) > 0
      error_message = "Keine Standard-Subnetze gefunden. VPC-Konfiguration und Lab-Region prüfen."
    }
  }
}
