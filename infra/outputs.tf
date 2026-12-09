output "instance_id" {
  description = "EC2-ID zum Wiederfinden, Prüfen und Stoppen der Instanz."
  value       = aws_instance.server.id
}

output "public_ip" {
  description = "Öffentliche IPv4; kann sich nach Stop/Start ändern."
  value       = aws_instance.server.public_ip
}

output "public_dns" {
  description = "Öffentlicher DNS-Name, sofern die VPC DNS-Hostnamen aktiviert hat."
  value       = aws_instance.server.public_dns
}

output "ami_id" {
  description = "Verwendete AMI. Für reproduzierbare Folgeläufe als Variable ami_id festlegen."
  value       = aws_instance.server.ami
}

output "ssh_command" {
  description = "SSH-Aufruf für PowerShell; der private Schlüssel ist die Datei ohne .pub."
  value       = format("ssh -i \"%s\" ec2-user@%s", trimsuffix(pathexpand(var.ssh_public_key_path), ".pub"), aws_instance.server.public_ip)
}
