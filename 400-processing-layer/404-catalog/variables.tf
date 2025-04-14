###########################################################
# VARIABLES
###########################################################
variable "aws_region" {
  default = "us-east-1"
}

##################################################################################################
# AMBEV CRAWLER VARIABLES
##################################################################################################
variable "cleaned_crawler_targets" {
  description = "Buckets target paths"
  type        = any
  default     = [
    "dimpdv/",
    "dpdv_unificada/",
    "fato_pdv_mes/",
    "ft_promax_nota_fiscal/",
  ]
}

variable "curated_crawler_targets" {
  description = "Buckets target paths"
  type        = any
  default     = [
    "dimpdv/",
    "dpdv_unificada/",
    "fato_pdv_mes/",
    "ft_promax_nota_fiscal/",
  ]
}