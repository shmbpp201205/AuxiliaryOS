/* SPDX-License-Identifier: LGPL-3.0-or-later */
#ifndef KERNEL_SOC_QCOM_PIANO_USB_ACPI_H
#define KERNEL_SOC_QCOM_PIANO_USB_ACPI_H

#include<kernel/soc/qcom/acpi.h>

static inline bool piano_usb_board(const void*fdt){
    if(!fdt_node_check_compatible(fdt,0,"xiaomi,piano") &&
       !fdt_node_check_compatible(fdt,0,"qcom,sm8750"))return true;
    static const char expected[]="Qualcomm Technologies, Inc. Piano based on SM8750";
    int length;
    const char*model=fdt_getprop(fdt,0,"model",&length);
    if(!model||length!=sizeof(expected)||memcmp(model,expected,sizeof(expected)))return false;
    const fdt32_t*board=fdt_getprop(fdt,0,"qcom,board-id",&length);
    return board&&length==2*sizeof(*board)&&fdt32_to_cpu(board[0])==0x40008&&
           !fdt32_to_cpu(board[1])&&!fdt_node_check_compatible(fdt,0,"qcom,sun");
}
#endif
