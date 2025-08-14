terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
  required_version = ">= 1.0"
}

provider "aws" {
  region = var.region
}

# Variables
variable "region" {
  type = string
}

variable "environment" {
  type = string
}

variable "project_name" {
  type = string
}

variable "vpc_cidr" {
  type    = string
  default = "10.0.0.0/16"
}

# Tags
locals {
  common_tags = {
    Environment = var.environment
    Project     = var.project_name
    ManagedBy   = "Terraform"
  }
}

# KMS Key for encryption
resource "aws_kms_key" "encryption_key" {
  description             = "KMS key for encrypting resources"
  deletion_window_in_days = 7
  enable_key_rotation    = true
  tags                   = local.common_tags
}

# VPC and Networking
resource "aws_vpc" "main" {
  cidr_block           = var.vpc_cidr
  enable_dns_hostnames = true
  enable_dns_support   = true
  tags                 = merge(local.common_tags, { Name = "${var.project_name}-vpc" })
}

resource "aws_subnet" "private" {
  vpc_id            = aws_vpc.main.id
  cidr_block        = cidrsubnet(var.vpc_cidr, 8, 1)
  availability_zone = "${var.region}a"
  tags              = merge(local.common_tags, { Name = "${var.project_name}-private-subnet" })
}

# Security Groups
resource "aws_security_group" "lambda" {
  name        = "${var.project_name}-lambda-sg"
  description = "Security group for Lambda functions"
  vpc_id      = aws_vpc.main.id

  egress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = merge(local.common_tags, { Name = "${var.project_name}-lambda-sg" })
}

resource "aws_security_group" "endpoints" {
  name        = "${var.project_name}-endpoint-sg"
  description = "Security group for VPC endpoints"
  vpc_id      = aws_vpc.main.id

  ingress {
    from_port       = 443
    to_port         = 443
    protocol        = "tcp"
    security_groups = [aws_security_group.lambda.id]
  }

  tags = merge(local.common_tags, { Name = "${var.project_name}-endpoint-sg" })
}

# VPC Endpoints
resource "aws_vpc_endpoint" "s3" {
  vpc_id       = aws_vpc.main.id
  service_name = "com.amazonaws.${var.region}.s3"
  vpc_endpoint_type = "Gateway"
  tags         = merge(local.common_tags, { Name = "${var.project_name}-s3-endpoint" })
}

resource "aws_vpc_endpoint" "dynamodb" {
  vpc_id       = aws_vpc.main.id
  service_name = "com.amazonaws.${var.region}.dynamodb"
  vpc_endpoint_type = "Gateway"
  tags         = merge(local.common_tags, { Name = "${var.project_name}-dynamodb-endpoint" })
}

resource "aws_vpc_endpoint" "sqs" {
  vpc_id             = aws_vpc.main.id
  service_name       = "com.amazonaws.${var.region}.sqs"
  vpc_endpoint_type  = "Interface"
  subnet_ids         = [aws_subnet.private.id]
  security_group_ids = [aws_security_group.endpoints.id]
  tags               = merge(local.common_tags, { Name = "${var.project_name}-sqs-endpoint" })
}

# S3 Bucket
resource "aws_s3_bucket" "extract_data_store" {
  bucket = "${var.project_name}-extract-data-store"
  tags   = local.common_tags
}

resource "aws_s3_bucket_server_side_encryption_configuration" "extract_data_store" {
  bucket = aws_s3_bucket.extract_data_store.id
  rule {
    apply_server_side_encryption_by_default {
      kms_master_key_id = aws_kms_key.encryption_key.arn
      sse_algorithm     = "aws:kms"
    }
  }
}

# SQS Queues
resource "aws_sqs_queue" "new_ingestion_dlq" {
  name              = "${var.project_name}-new-ingestion-dlq"
  kms_master_key_id = aws_kms_key.encryption_key.arn
  tags              = local.common_tags
}

resource "aws_sqs_queue" "new_ingestion" {
  name                       = "${var.project_name}-new-ingestion"
  kms_master_key_id         = aws_kms_key.encryption_key.arn
  redrive_policy            = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.new_ingestion_dlq.arn
    maxReceiveCount     = 3
  })
  tags                      = local.common_tags
}

resource "aws_sqs_queue" "new_chunk_dlq" {
  name              = "${var.project_name}-new-chunk-dlq"
  kms_master_key_id = aws_kms_key.encryption_key.arn
  tags              = local.common_tags
}

resource "aws_sqs_queue" "new_chunk" {
  name                       = "${var.project_name}-new-chunk"
  kms_master_key_id         = aws_kms_key.encryption_key.arn
  redrive_policy            = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.new_chunk_dlq.arn
    maxReceiveCount     = 3
  })
  tags                      = local.common_tags
}

# DynamoDB Table
resource "aws_dynamodb_table" "data_chunk" {
  name           = "${var.project_name}-data-chunk"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "id"
  server_side_encryption {
    enabled     = true
    kms_key_arn = aws_kms_key.encryption_key.arn
  }

  attribute {
    name = "id"
    type = "S"
  }

  tags = local.common_tags
}

# EventBridge Rule
resource "aws_cloudwatch_event_rule" "rag_generation" {
  name                = "${var.project_name}-rag-generation"
  description         = "Triggers data ingestion pipeline"
  schedule_expression = "rate(1 hour)"
  tags                = local.common_tags
}

resource "aws_cloudwatch_event_target" "lambda_target" {
  rule      = aws_cloudwatch_event_rule.rag_generation.name
  target_id = "SendToLambda"
  arn       = aws_lambda_function.data_ingestion.arn
}

# Lambda Functions
resource "aws_lambda_function" "data_ingestion" {
  filename         = "data_ingestion.zip"
  function_name    = "${var.project_name}-data-ingestion"
  role            = aws_iam_role.lambda_role.arn
  handler         = "index.handler"
  runtime         = "nodejs18.x"
  
  vpc_config {
    subnet_ids         = [aws_subnet.private.id]
    security_group_ids = [aws_security_group.lambda.id]
  }

  environment {
    variables = {
      SQS_QUEUE_URL = aws_sqs_queue.new_ingestion.url
    }
  }

  tags = local.common_tags
}

resource "aws_lambda_function" "data_extract" {
  filename         = "data_extract.zip"
  function_name    = "${var.project_name}-data-extract"
  role            = aws_iam_role.lambda_role.arn
  handler         = "index.handler"
  runtime         = "nodejs18.x"

  vpc_config {
    subnet_ids         = [aws_subnet.private.id]
    security_group_ids = [aws_security_group.lambda.id]
  }

  environment {
    variables = {
      S3_BUCKET     = aws_s3_bucket.extract_data_store.id
      SQS_QUEUE_URL = aws_sqs_queue.new_chunk.url
    }
  }

  tags = local.common_tags
}

resource "aws_lambda_function" "data_chunk" {
  filename         = "data_chunk.zip"
  function_name    = "${var.project_name}-data-chunk"
  role            = aws_iam_role.lambda_role.arn
  handler         = "index.handler"
  runtime         = "nodejs18.x"

  vpc_config {
    subnet_ids         = [aws_subnet.private.id]
    security_group_ids = [aws_security_group.lambda.id]
  }

  environment {
    variables = {
      DYNAMODB_TABLE = aws_dynamodb_table.data_chunk.name
    }
  }

  tags = local.common_tags
}

# Lambda Event Source Mappings
resource "aws_lambda_event_source_mapping" "sqs_extract" {
  event_source_arn = aws_sqs_queue.new_ingestion.arn
  function_name    = aws_lambda_function.data_extract.arn
  batch_size       = 1
}

resource "aws_lambda_event_source_mapping" "sqs_chunk" {
  event_source_arn = aws_sqs_queue.new_chunk.arn
  function_name    = aws_lambda_function.data_chunk.arn
  batch_size       = 1
}

# IAM Roles and Policies
resource "aws_iam_role" "lambda_role" {
  name = "${var.project_name}-lambda-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })

  tags = local.common_tags
}

resource "aws_iam_role_policy" "lambda_policy" {
  name = "${var.project_name}-lambda-policy"
  role = aws_iam_role.lambda_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "sqs:SendMessage",
          "sqs:ReceiveMessage",
          "sqs:DeleteMessage",
          "sqs:GetQueueAttributes"
        ]
        Resource = [
          aws_sqs_queue.new_ingestion.arn,
          aws_sqs_queue.new_chunk.arn
        ]
      },
      {
        Effect = "Allow"
        Action = [
          "s3:PutObject",
          "s3:GetObject"
        ]
        Resource = "${aws_s3_bucket.extract_data_store.arn}/*"
      },
      {
        Effect = "Allow"
        Action = [
          "dynamodb:PutItem"
        ]
        Resource = aws_dynamodb_table.data_chunk.arn
      },
      {
        Effect = "Allow"
        Action = [
          "ec2:CreateNetworkInterface",
          "ec2:DescribeNetworkInterfaces",
          "ec2:DeleteNetworkInterface"
        ]
        Resource = "*"
      },
      {
        Effect = "Allow"
        Action = [
          "kms:Decrypt",
          "kms:GenerateDataKey"
        ]
        Resource = aws_kms_key.encryption_key.arn
      }
    ]
  })
}