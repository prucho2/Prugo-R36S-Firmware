/* SPDX-License-Identifier: GPL-2.0-only */
/* Minimal ARM EABI helper for Service 02B, whose BusyBox lacks ln.
 * Arguments: TARGET LINK. No shell, no disk operations beyond symlink(2).
 * Used only with explicitly checked RAM/configfs paths in USB preflight.
 * Build: clang --target=armv7-linux-gnueabihf -c symlink_helper_arm.S -o link.o
 * ld.lld -m armelf_linux_eabi -static -s -z max-page-size=4096 --build-id=none link.o -o link
 */
.syntax unified
.arch armv7-a
.arm
.global _start
.type _start,%function
_start:
    ldr r0, [sp]
    cmp r0, #3
    bne fail
    ldr r0, [sp, #8]
    ldr r1, [sp, #12]
    mov r7, #83
    svc #0
    cmp r0, #0
    bne fail
    mov r0, #0
    b exit
fail:
    mov r0, #1
exit:
    mov r7, #1
    svc #0
.size _start, .-_start
