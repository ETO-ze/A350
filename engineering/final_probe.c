/* Host-only test shim. State is copied, not restored into the running trial.
 * Build with the virtual configuration and tests/bridge.c in one unit. */
#include "tests/bridge.c"
#include <string.h>
typedef struct {
    uint32_t ticks, nominal_errors, matrix, admitted, rejected, advances;
    uint32_t lock_violation, proof_violation, permit_violation, fault_do;
    uint32_t flags, flag_violation, wrong_reason, unknown;
    uint32_t one[12], admitted_one[12], errors[32];
} Count;

static void classify(const Control *r, const Motion *m, unsigned f, unsigned d, Count *a) {
    if (r->mode == TRIPPED) {
        a->rejected++;
        a->fault_do += !!r->outputs;
        if (!r->error || r->error >= 32) a->unknown++;
        else a->errors[r->error]++;
        if (!(d & D_OK) && r->error != E_PERMIT) a->wrong_reason++;
        if ((d & D_OK) && !(d & D_AIR) && r->error != E_AIR) a->wrong_reason++;
        return;
    }
    a->admitted++;
    if (r->mode != EXECUTE && r->mode != HOLD) a->unknown++;
    if (r->mode == HOLD || r->stage != c.stage) a->advances++;
    if ((d & 12) != 12) a->permit_violation++;
    if ((r->outputs & O_FREE) && (d & 3) != 3) a->lock_violation++;
    if (m->path && m->wrist) {
        /* Decode from the station drawing (wire order FIO IN1..8).
           A moving T1 needs LS8 + locked + ID1 + exactly its jaw position.
           T2 needs LS8 + locked + ID2 and the requested pressure state. */
        unsigned expect = m->wrist==1 ? ((m->do_bits&2) ? 0xc5u : 0x95u)
                                      : ((m->do_bits&4) ? 0xa9u : 0x89u);
        if (f != expect || (r->outputs & 1)) a->proof_violation++;
    }
    if (m->path && !m->wrist && (m->do_bits & O_FREE) && f != 2) a->proof_violation++;
}

API int scan_inputs(unsigned fio, unsigned di, unsigned flags, Count *a) {
    if (c.mode != EXECUTE || flags != 3) return 1;
    const Motion *m=motion(&c);
    if (!m || !a || fio>255 || di>15) return 2;
    a->ticks++;
    for (unsigned d=0; d<16; d++) {
        for (unsigned f=0; f<256; f++) {
            Control r=c;
            tick(&r, (Inputs){f,d,1,1,0});
            a->matrix++;
            classify(&r,m,f,d,a);
            unsigned diff=(fio^f) | ((di^d)<<8);
            if (!diff && r.mode==TRIPPED) a->nominal_errors++;
            if (diff && !(diff & (diff-1))) {
                unsigned n=0;
                while (((diff>>n)&1u)==0u) ++n;
                a->one[n]++;
                if (r.mode!=TRIPPED) a->admitted_one[n]++;
            }
        }
    }
    for (unsigned x=0; x<8; x++) {
        if (x==3) continue;
        Control r=c;
        tick(&r,(Inputs){fio,di,x&1,(x>>1)&1,(x>>2)&1});
        a->flags++;
        unsigned reason=(x&4)?E_STOP:(!(x&2))?E_POWER:E_FIO;
        if (r.mode!=TRIPPED || r.outputs || r.error != reason) a->flag_violation++;
    }
    return 0;
}
API size_t counter_bytes(void){return sizeof(Count);}
