variable "aws_region" {
  description = "AWS-Region des Learner Labs; Frankfurt wurde für dieses Projekt ausgewählt."
  type        = string
  default     = "eu-central-1"
}

variable "project_name" {
  description = "Präfix der Ressourcennamen und Name-Tag der Instanz."
  type        = string
  default     = "tictactest-timeo"

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{2,39}$", var.project_name))
    error_message = "3 bis 40 Kleinbuchstaben, Ziffern oder Bindestriche; mit einem Buchstaben beginnen."
  }
}

variable "instance_type" {
  description = "Kleine x86_64-Instanz für den IaC-Auftrag."
  type        = string
  default     = "t3.micro"

  validation {
    condition     = contains(["t2.micro", "t3.micro"], var.instance_type)
    error_message = "Für diesen Grundlagenauftrag nur t2.micro oder t3.micro verwenden."
  }
}

variable "ssh_cidr" {
  description = "Öffentliche IPv4 des eigenen Rechners als /32, z.B. 203.0.113.10/32."
  type        = string

  validation {
    condition     = can(cidrnetmask(var.ssh_cidr)) && endswith(var.ssh_cidr, "/32")
    error_message = "SSH nur für eine einzelne gültige IPv4-Adresse mit /32 freigeben."
  }
}

variable "ssh_public_key_path" {
  description = "Pfad zum lokal erzeugten öffentlichen OpenSSH-Schlüssel; niemals zum privaten Schlüssel."
  type        = string
}

variable "ami_id" {
  description = "Optional eine zuvor geprüfte Amazon-Linux-2023-x86_64-AMI festlegen. Ohne Angabe wird eine aktuelle gesucht."
  type        = string
  default     = null

  validation {
    condition     = var.ami_id == null ? true : can(regex("^ami-[0-9a-f]+$", var.ami_id))
    error_message = "Eine AMI-ID beginnt mit ami- und enthält danach hexadezimale Zeichen."
  }
}
