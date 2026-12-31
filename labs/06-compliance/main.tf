terraform {
  required_version = ">= 1.6"
}

# Offline configuration contract. No providers and no infrastructure resources.
variable "snapshot" {
  type    = string
  default = "observed"
  validation {
    condition     = contains(["baseline", "observed", "remediated"], var.snapshot)
    error_message = "Choose one of the three lab snapshots."
  }
}
locals {
  portfolio = jsondecode(file("${path.module}/inventory.json"))
}
output "controls" {
  value = local.portfolio[var.snapshot]
}
