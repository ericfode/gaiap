#include "state.h"

EXPORT(set_up) void set_up(void) { set_up_core(); }
EXPORT(sample) Sample *sample_place(void) { return &sample; }
EXPORT(before) State *before_place(void) { return &before; }
EXPORT(ours) State *ours_place(void) { return &ours; }
EXPORT(state_size) u32 state_size(void) { return offsetof(State, figures); }

EXPORT(play) void play(void) {
  if (outcome.state != AGAIN) {
    pour_into_core();
    forget_code();
  }
  run_in_core(1);
}

EXPORT(look) int look(void) {
  pour_from_core();
  return outcome.state != AGAIN;
}
