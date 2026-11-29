packer {
  required_version = ">= 1.10.0"
  required_plugins {
    qemu = {
      version = ">= 1.1.0"
      source  = "github.com/hashicorp/qemu"
    }
  }
}

variable "wirebus_version" {
  type    = string
  default = "1.2.0"
}

variable "ubuntu_iso_url" {
  type    = string
  default = "https://releases.ubuntu.com/24.04/ubuntu-24.04.2-live-server-amd64.iso"
}

variable "ubuntu_iso_checksum" {
  type    = string
  default = "file:https://releases.ubuntu.com/24.04/SHA256SUMS"
}

variable "ssh_username" {
  type    = string
  default = "wirebus"
}

variable "ssh_password" {
  type      = string
  sensitive = true
}

source "qemu" "wirebus_noble" {
  vm_name          = "wirebus-v${var.wirebus_version}-amd64.qcow2"
  iso_url          = var.ubuntu_iso_url
  iso_checksum     = var.ubuntu_iso_checksum
  output_directory = "../dist/packer-wirebus-${var.wirebus_version}"
  disk_size        = "24G"
  format           = "qcow2"
  cpus             = 4
  memory           = 4096
  accelerator      = "kvm"
  headless         = true
  http_directory   = "autoinstall"
  ssh_username     = var.ssh_username
  ssh_password     = var.ssh_password
  ssh_timeout      = "25m"
  shutdown_command = "sudo shutdown -P now"
  boot_wait        = "5s"
  boot_command = [
    "c<wait>",
    "linux /casper/vmlinuz --- autoinstall ds='nocloud-net;s=http://{{ .HTTPIP }}:{{ .HTTPPort }}/'<enter><wait>",
    "initrd /casper/initrd<enter><wait>",
    "boot<enter>"
  ]
}

build {
  name    = "wirebus-appliance"
  sources = ["source.qemu.wirebus_noble"]

  provisioner "file" {
    source      = "../"
    destination = "/tmp/wirebus-src"
  }

  provisioner "shell" {
    inline = [
      "sudo bash /tmp/wirebus-src/build-scripts/install-wirebus.sh --full --desktop",
      "sudo rm -rf /tmp/wirebus-src",
      "wirebus-cli doctor"
    ]
  }
}
