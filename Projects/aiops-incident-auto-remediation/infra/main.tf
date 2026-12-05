terraform {
  required_version = ">= 1.6.0"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
  }
}

provider "azurerm" {
  features {}
}

variable "prefix" {
  type    = string
  default = "aiops-demo"
}

variable "location" {
  type    = string
  default = "eastus2"
}

resource "azurerm_resource_group" "aiops" {
  name     = "rg-${var.prefix}"
  location = var.location
}

resource "azurerm_log_analytics_workspace" "telemetry" {
  name                = "law-${var.prefix}"
  location            = azurerm_resource_group.aiops.location
  resource_group_name = azurerm_resource_group.aiops.name
  sku                 = "PerGB2018"
  retention_in_days   = 30
}

resource "azurerm_eventhub_namespace" "stream" {
  name                          = "evhns-${var.prefix}"
  location                      = azurerm_resource_group.aiops.location
  resource_group_name           = azurerm_resource_group.aiops.name
  sku                           = "Standard"
  capacity                      = 1
  public_network_access_enabled = false
}

resource "azurerm_eventhub" "telemetry_stream" {
  name                = "evh-telemetry-triage"
  namespace_name      = azurerm_eventhub_namespace.stream.name
  resource_group_name = azurerm_resource_group.aiops.name
  partition_count     = 2
  message_retention   = 1
}

resource "azurerm_user_assigned_identity" "triage_agent" {
  name                = "id-${var.prefix}-triage"
  location            = azurerm_resource_group.aiops.location
  resource_group_name = azurerm_resource_group.aiops.name
}

resource "azurerm_user_assigned_identity" "remediator" {
  name                = "id-${var.prefix}-remediator"
  location            = azurerm_resource_group.aiops.location
  resource_group_name = azurerm_resource_group.aiops.name
}

resource "azurerm_dashboard_grafana" "aiops" {
  name                              = "graf-${var.prefix}"
  resource_group_name               = azurerm_resource_group.aiops.name
  location                          = azurerm_resource_group.aiops.location
  grafana_major_version             = 10
  api_key_enabled                   = false
  deterministic_outbound_ip_enabled = true
  public_network_access_enabled     = false

  identity {
    type = "SystemAssigned"
  }
}
