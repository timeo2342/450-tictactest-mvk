output "deployment_variables" {
  value = {
    TARGET_ENVIRONMENT = var.environment
    AWS_ACCOUNT_ID     = data.aws_caller_identity.current.account_id
    AWS_REGION         = var.settings.aws_region
    INSTANCE_ID        = aws_instance.server.id
    SITE_BUCKET        = data.aws_s3_bucket.frontend.id
    DELIVERY_BUCKET    = data.aws_s3_bucket.deployment.id
    FRONTEND_URL       = local.frontend_url
    CONSOLE_URL        = local.console_url
    CONFIG_REVISION = sha256(jsonencode({
      bootstrap     = local.bootstrap
      configuration = aws_s3_object.config.content
      launcher      = aws_s3_object.launcher.content
      ami           = aws_instance.server.ami
      instance_type = aws_instance.server.instance_type
      profile       = aws_instance.server.iam_instance_profile
    }))
  }
}

output "public_ip" {
  value = aws_eip.console.public_ip
}

output "bootstrap_script" {
  value = local.bootstrap
}
