terraform {
  required_version = ">= 1.8"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
  }
}
provider "azurerm" {
  features {}
  subscription_id = var.subscription_id
}

variable "subscription_id" {
  type = string
}
variable "location" {
  type    = string
  default = "canadacentral"
}
variable "resource_group_name" {
  type    = string
  default = "rg-govflow-demo"
}
variable "cluster_name" {
  type    = string
  default = "aks-govflow-demo"
}

resource "azurerm_resource_group" "demo" {
  name     = var.resource_group_name
  location = var.location
  tags     = { project = "govflow-ai", environment = "demo" }
}

resource "azurerm_kubernetes_cluster" "demo" {
  name                               = var.cluster_name
  location                           = azurerm_resource_group.demo.location
  resource_group_name                = azurerm_resource_group.demo.name
  dns_prefix                         = var.cluster_name
  oidc_issuer_enabled                = true
  workload_identity_enabled          = true
  role_based_access_control_enabled = true
  local_account_disabled    = true

  default_node_pool {
    name       = "system"
    node_count = 1
    vm_size    = "Standard_D2s_v5"
  }
  identity {
    type = "SystemAssigned"
  }
  azure_active_directory_role_based_access_control {
    azure_rbac_enabled = true
  }
  network_profile {
    network_plugin = "azure"
  }
  tags = { project = "govflow-ai", environment = "demo" }
}

output "cluster_name" {
  value = azurerm_kubernetes_cluster.demo.name
}
output "resource_group" {
  value = azurerm_resource_group.demo.name
}
