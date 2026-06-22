resource "aws_vpc" "this" {
  cidr_block           = var.vpc_cidr
  enable_dns_hostnames = true
  enable_dns_support   = true

  tags = {
    Name = "${var.env_name}-${var.project}-vpc"
  }
}

resource "aws_subnet" "public" {
  vpc_id                  = aws_vpc.this.id
  cidr_block              = var.public_cidr
  map_public_ip_on_launch = true

  tags = {
    Name = "${var.env_name}-${var.project}-public"
  }
}

resource "aws_subnet" "private" {
  vpc_id     = aws_vpc.this.id
  cidr_block = var.private_cidr

  tags = {
    Name = "${var.env_name}-${var.project}-private"
  }
}

resource "aws_security_group" "database" {
  name   = "${var.env_name}-${var.project}-db-sg"
  vpc_id = aws_vpc.this.id
}

resource "aws_security_group_rule" "db_from_private" {
  type              = "ingress"
  from_port         = 5432
  to_port           = 5432
  protocol          = "tcp"
  cidr_blocks       = [var.private_cidr]
  security_group_id = aws_security_group.database.id
  description       = "Allow PostgreSQL from private data platform subnet"
}

output "private_subnet_ids" {
  value = [aws_subnet.private.id]
}

output "database_security_group_id" {
  value = aws_security_group.database.id
}
