variable "region" {
  type    = string
  default = "ap-northeast-2"
}

variable "env_name" {
  type    = string
  default = "prod"
}

variable "project" {
  type    = string
  default = "data-platform"
}

variable "vpc_cidr" {
  type    = string
  default = "10.10.0.0/16"
}

variable "public_cidr" {
  type    = string
  default = "10.10.1.0/24"
}

variable "private_cidr" {
  type    = string
  default = "10.10.10.0/24"
}

variable "db_username" {
  type      = string
  sensitive = true
}

variable "db_password" {
  type      = string
  sensitive = true
}
