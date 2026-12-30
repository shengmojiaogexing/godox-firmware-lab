/* Enter after address filtering, with {wire,lr} saved by the direct
 * dispatcher. Bit 0 remains the persisted STD preference. On AUTO only,
 * even values are volatile: 0 idle, 0xfe open, (wire+1)*2 claimed.
 * The display, toggle and save paths must consume only the preference.
 * The native selector still needs the borrowed profile after B4. */
    push {r2}
#ifdef SEGMENT_STROBE
    ldr r0,cfg_store
#else
    adds r0,r4,#2
#endif
    ldrb r2,[r0]
    cmp r2,#1
    beq window_end
    cmp r1,#0xb3
    bne window_close
    movs r2,#254
    b window_write
window_close:
    cmp r1,#0xb4
    beq window_reset
    cmp r1,#0xc0
    bne window_group
    ldr r2,[sp]
    cmp r2,#1
    beq window_end
window_reset:
    movs r2,#0
    b window_write
window_group:
    cmp r2,#0
    beq window_end
    ldr r2,[sp,#4]
    adds r2,#1
    lsls r2,#1
    cmp r1,#0xe5
    beq window_write
    cmp r1,#0xb9
    bne window_end
    ldrb r0,[r0]
    cmp r0,r2
    bne window_end
    pop {r2}
    pop {r0}
    movs r0,#0
    movs r3,#1
    pop {pc}
window_write:
    strb r2,[r0]
window_end:
    pop {r2}
