/* Trace v2 is a separate listen-only build. All CAN identities are observed,
 * no request path or host command channel is compiled into this variant. */
#ifndef TRACE_H
#define TRACE_H
#include "a350.h"
#if !A350_TRACE || A350_ACTIVE || A350_TEST_IMAGE
#error "Trace is incompatible with motion and emulator profiles"
#endif
enum {TRACE_LEN=252};
void trace_rx(unsigned bus,const Frame *f,uint32_t now);
void trace_bad_frame(unsigned bus);
void trace_late(void);
void trace_report(const Control *c,uint8_t *out,uint32_t now,bool can_up);
#endif
