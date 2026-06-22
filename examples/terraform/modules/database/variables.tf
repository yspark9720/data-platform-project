variable "name" { type = string }
variable "subnet_ids" { type = list(string) }
variable "security_group_ids" { type = list(string) }
variable "db_username" { type = string, sensitive = true }
variable "db_password" { type = string, sensitive = true }
