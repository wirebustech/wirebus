# WireBus Bootable Linux ISO & VM Appliance Builder (`iso-builder/`)

Reproducible build recipes to produce a bootable **Ubuntu 24.04 LTS (Noble Numbat)** WireBus OS ISO or KVM/VMware/Proxmox appliance image bundling all **31 functional modules**, **WireBus Engineering Studio GUI**, the **24-protocol / 15-port Universal Bus**, **Continuum WRA**, hardware `udev`/`SocketCAN`/`HART` rules, and first-boot provisioning.

## Option 1: Bootable Live USB / Bare-Metal ISO (`live-build`)

```bash
sudo apt-get update && sudo apt-get install -y live-build debootstrap squashfs-tools xorriso
sudo bash iso-builder/build-wirebus-iso.sh --profile desktop   # or --profile headless
```

Outputs:
- `dist/wirebus-v<VERSION>-desktop-amd64.iso`
- `dist/wirebus-v<VERSION>-desktop-amd64.iso.sha256`

## Option 2: Automated VM Appliance Image (`Packer` + QEMU/KVM)

```bash
cp iso-builder/autoinstall/user-data.example iso-builder/autoinstall/user-data
# Edit user-data with your SHA-512 password hash & SSH public key (never commit user-data!)
packer init iso-builder/wirebus.pkr.hcl
packer build -var "ssh_password=<ephemeral_build_pwd>" iso-builder/wirebus.pkr.hcl
```
