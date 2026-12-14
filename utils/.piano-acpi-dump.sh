#!/bin/bash
# SPDX-License-Identifier: LGPL-3.0-or-later
# Build the device-tree ACPI description library for the host and run it:
#   utils/acpi-dt-dump.sh <dtb> <output directory>
# The tables match what the kernel's provider adds, minus the services
# (SMEM, SPMI arbiter, shared page) only a running system can answer.
set -euo pipefail
TOPDIR="$(cd "$(dirname "$0")/.." && pwd)"
[ $# -eq 2 ] || { echo "usage: $0 <dtb> <output directory>" >&2; exit 2; }
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$2"
DT="$TOPDIR/kernel/drivers/base/acpi/dt"
FDT="$TOPDIR/libs/libfdt/upstream/libfdt"
mapfile -t DRIVERS < <(make -s -f "$TOPDIR/kernel/drivers/acpi.mk" ACPI_DT_HOST=1 acpi-sources)
for i in "${!DRIVERS[@]}";do if [[ "${DRIVERS[$i]}" == "kernel/drivers/pci/ecam.c" ]]; then DRIVERS[$i]="kernel/drivers/pci/.piano-acpi-ecam.c"; fi; if [[ "${DRIVERS[$i]}" == "kernel/drivers/usb/dwc3/dwc3-host/driver.c" ]]; then DRIVERS[$i]="kernel/drivers/usb/dwc3/dwc3-host/.piano-acpi-driver.c"; fi; if [[ "${DRIVERS[$i]}" == "kernel/drivers/usb/dwc3/dwc3-qcom.c" ]]; then DRIVERS[$i]="kernel/drivers/usb/dwc3/.piano-acpi-dwc3-qcom.c"; fi; DRIVERS[$i]="$TOPDIR/${DRIVERS[$i]}";done
${CC:-cc} -O1 -Wall -Wextra -Wno-unused-parameter -DACPI_DT_HOST -DCONFIG_USB_DWC3=1 \
	-I"$TOPDIR/include" -I"$FDT" -I"$DT" -o "$WORK/acpi-dt-dump" \
	"$TOPDIR/utils/.piano-acpi-dump.c" $(find "$DT" -maxdepth 1 -name '*.c' ! -name provider.c | sort) "${DRIVERS[@]}" \
	"$TOPDIR/kernel/firmware/acpi/supply-ready.c" "$TOPDIR/kernel/firmware/acpi/aml/bytes.c" "$FDT/fdt.c" "$FDT/fdt_ro.c" "$FDT/fdt_strerror.c" \
	"$FDT/fdt_addresses.c" "$FDT/fdt_rw.c" "$FDT/fdt_wip.c"
"$WORK/acpi-dt-dump" "$1" "$2"
