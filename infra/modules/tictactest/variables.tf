variable "environment" {
  type = string
  validation {
    condition     = contains(["staging", "prod"], var.environment)
    error_message = "Use staging or prod."
  }
}

variable "settings" {
  type = object({
    aws_region          = optional(string, "eu-central-1")
    project             = optional(string, "tictactest")
    instance_type       = optional(string, "t3.micro")
    instance_profile    = optional(string, "LabInstanceProfile")
    ami_id              = optional(string)
    subnet_id           = optional(string)
    console_hostname    = optional(string, "")
    public_ip_tls       = optional(bool, false)
    ssh_cidr            = optional(string)
    ssh_public_key_path = optional(string)
    legacy_prefix       = optional(string)
    bootstrap_on_launch = optional(bool, true)
    ttyd_sha256         = string
    caddy_sha256        = string
  })
  validation {
    condition = (
      can(regex("^[a-z][a-z0-9-]{1,19}[a-z0-9]$", var.settings.project)) &&
      (var.settings.console_hostname == "" || can(regex("^[a-z0-9][a-z0-9.-]*[.][a-z]{2,}$", var.settings.console_hostname))) &&
      (var.settings.ssh_cidr == null ? var.settings.ssh_public_key_path == null :
      can(cidrnetmask(var.settings.ssh_cidr)) && endswith(var.settings.ssh_cidr, "/32") && var.settings.ssh_public_key_path != null) &&
      can(regex("^[0-9a-f]{64}$", var.settings.ttyd_sha256)) &&
      can(regex("^[0-9a-f]{64}$", var.settings.caddy_sha256))
    )
    error_message = "Use a short project prefix, a DNS hostname, a paired SSH key and IPv4 /32 if needed, and both published SHA-256 values."
  }
}
