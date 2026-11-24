terraform {
  required_version = ">= 1.5"
  required_providers {
    aws = {
      source = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}
provider "aws" {
  region = "ap-northeast-1"
}
variable "enable_lab" {
  type = bool
  default = false
}
resource "aws_ebs_volume" "test" {
  count = var.enable_lab ? 1 : 0
  availability_zone = "ap-northeast-1a"
  size = 1
  type = "gp3"
  encrypted = true
  tags = {
    Name = "sentinel-validation"
  }
}
output "volume_ids" {
  value = aws_ebs_volume.test[*].id
}
