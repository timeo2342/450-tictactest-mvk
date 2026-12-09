terraform {
  required_version = ">= 1.10.0, < 2.0.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

variable "settings" {
  description = "Umgebungsspezifische Eingaben. Die Typen validiert das gemeinsame Modul."
  type        = any
}

provider "aws" {
  region = lookup(var.settings, "aws_region", "eu-central-1")
  default_tags {
    tags = {
      Project     = lookup(var.settings, "project", "tictactest")
      Environment = "staging"
      ManagedBy   = "OpenTofu"
    }
  }
}

module "tictactest" {
  source      = "../../modules/tictactest"
  environment = "staging"
  settings    = var.settings
}

output "deployment_variables" {
  value = module.tictactest.deployment_variables
}

output "public_ip" {
  value = module.tictactest.public_ip
}

output "bootstrap_script" {
  value = module.tictactest.bootstrap_script
}
