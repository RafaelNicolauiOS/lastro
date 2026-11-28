# Banco Lab (FICTÍCIO): infraestrutura de referência, com ERROS PLANTADOS (ver ../ERROS_ESPERADOS.md).
# Endereços 10.x e nomes *.example; nada aqui corresponde a uma instituição real.
# Pode ser aplicado no LocalStack (lab/docker-compose.yml), mas o Lastro só lê o HCL.

terraform {
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.0" }
  }
}

provider "aws" {
  region                      = "sa-east-1"
  access_key                  = "test"
  secret_key                  = "test"
  skip_credentials_validation = true
  skip_requesting_account_id  = true
  endpoints {
    ec2  = "http://localhost:4566"
    logs = "http://localhost:4566"
  }
}

# ------------------------------------------------------------------ redes

resource "aws_vpc" "pix" {
  cidr_block = "10.10.0.0/16"
  tags       = { Name = "vpc-pix", ambiente = "pix" }
}

resource "aws_vpc" "corporativa" {
  cidr_block = "10.20.0.0/16"
  tags       = { Name = "vpc-corporativa", ambiente = "corporativo" }
}

resource "aws_subnet" "pix_a" {
  vpc_id     = aws_vpc.pix.id
  cidr_block = "10.10.1.0/24"
}

resource "aws_subnet" "corp_a" {
  vpc_id     = aws_vpc.corporativa.id
  cidr_block = "10.20.1.0/24"
}

resource "aws_subnet" "corp_publica" {
  vpc_id     = aws_vpc.corporativa.id
  cidr_block = "10.20.100.0/24"
}

# --------------------------------------------------------- security groups

resource "aws_security_group" "spi" {
  name   = "sg-spi"
  vpc_id = aws_vpc.pix.id

  ingress {
    description = "SSH liberado temporariamente para fornecedor"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    description = "Mensageria RSFN pela rede dedicada"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["10.10.0.0/16"]
  }
}

resource "aws_security_group" "corp" {
  name   = "sg-corp"
  vpc_id = aws_vpc.corporativa.id

  ingress {
    from_port   = 0
    to_port     = 65535
    protocol    = "tcp"
    cidr_blocks = ["10.20.0.0/16"]
  }
}

resource "aws_security_group" "site_publico" {
  name   = "sg-site"
  vpc_id = aws_vpc.corporativa.id

  ingress {
    description = "Site institucional: público por definição, não crítico"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

# ---------------------------------------------------- recursos computacionais

resource "aws_instance" "spi_gateway" {
  ami                    = "ami-00000000000lab01"
  instance_type          = "m6i.large"
  subnet_id              = aws_subnet.pix_a.id
  vpc_security_group_ids = [aws_security_group.spi.id]
  tags                   = { Name = "spi-gateway", ambiente = "pix", criticidade = "critica" }
}

resource "aws_instance" "dict_cache" {
  ami                    = "ami-00000000000lab02"
  instance_type          = "r6i.large"
  subnet_id              = aws_subnet.pix_a.id
  vpc_security_group_ids = [aws_security_group.spi.id]
  tags                   = { Name = "dict-cache", ambiente = "pix", criticidade = "critica" }
}

resource "aws_instance" "erp" {
  ami                    = "ami-00000000000lab03"
  instance_type          = "m6i.xlarge"
  subnet_id              = aws_subnet.corp_a.id
  vpc_security_group_ids = [aws_security_group.corp.id]
  tags                   = { Name = "erp", ambiente = "corporativo", criticidade = "alta" }
}

resource "aws_instance" "pix_relatorios" {
  ami                    = "ami-00000000000lab04"
  instance_type          = "t3.medium"
  subnet_id              = aws_subnet.corp_a.id
  vpc_security_group_ids = [aws_security_group.corp.id]
  tags                   = { Name = "pix-relatorios", ambiente = "pix", criticidade = "media" }
}

resource "aws_vpc_peering_connection" "pix_corp" {
  vpc_id      = aws_vpc.pix.id
  peer_vpc_id = aws_vpc.corporativa.id
  auto_accept = true
  tags        = { Name = "atalho-relatorios" }
}

resource "aws_lb" "site" {
  name            = "site-institucional"
  subnets         = [aws_subnet.corp_publica.id]
  security_groups = [aws_security_group.site_publico.id]
  tags            = { ambiente = "corporativo", criticidade = "baixa" }
}

# ------------------------------------------------------- trilhas de auditoria

resource "aws_kms_key" "logs" {
  description = "Chave dos logs de auditoria (lab)"
}

resource "aws_cloudtrail" "principal" {
  name                       = "trilha-principal"
  s3_bucket_name             = "banco-lab-trilhas"
  is_multi_region_trail      = true
  enable_log_file_validation = false
  enable_logging             = true
  kms_key_id                 = aws_kms_key.logs.arn
}

resource "aws_cloudwatch_log_group" "auditoria_spi" {
  name              = "/banco-lab/auditoria/spi"
  retention_in_days = 30
  kms_key_id        = aws_kms_key.logs.arn
  tags              = { auditoria = "true", ambiente = "pix" }
}

resource "aws_cloudwatch_log_group" "auditoria_acessos" {
  name              = "/banco-lab/auditoria/acessos"
  retention_in_days = 0
  kms_key_id        = aws_kms_key.logs.arn
  tags              = { auditoria = "true" }
}

resource "aws_cloudwatch_log_group" "debug_app" {
  name              = "/banco-lab/debug/app"
  retention_in_days = 3
  tags              = { auditoria = "false" }
}
