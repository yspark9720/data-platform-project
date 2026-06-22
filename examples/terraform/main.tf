terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = {
      Environment = var.env_name
      Project     = var.project
      ManagedBy   = "Terraform"
      Portfolio   = "true"
    }
  }
}

module "network" {
  source = "./modules/network"

  env_name     = var.env_name
  project      = var.project
  vpc_cidr     = var.vpc_cidr
  private_cidr = var.private_cidr
  public_cidr  = var.public_cidr
}

module "database" {
  source = "./modules/database"

  name               = "${var.env_name}-${var.project}-postgres"
  subnet_ids         = module.network.private_subnet_ids
  security_group_ids = [module.network.database_security_group_id]
  db_username        = var.db_username
  db_password        = var.db_password
}
