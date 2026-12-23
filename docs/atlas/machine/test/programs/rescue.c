#include <setjmp.h>
#include <signal.h>
#include <stdio.h>

static sigjmp_buf shore;

static void on_fault(int signal) { siglongjmp(shore, signal); }

static int dive(volatile int depth) {
  volatile char ballast[4096];
  ballast[0] = (char)depth;
  return dive(depth + 1) + ballast[0];
}

int main(void) {
  static char spare[1 << 16];
  sigaltstack(&(stack_t){ .ss_sp = spare, .ss_size = sizeof spare }, 0);
  struct sigaction act = { .sa_handler = on_fault, .sa_flags = SA_ONSTACK };
  sigaction(SIGSEGV, &act, 0);
  sigaction(SIGFPE, &act, 0);
  volatile int one = 1, none = 0;
  int signal = sigsetjmp(shore, 1);
  if (!signal) printf("%d\n", one / none);
  printf("survived signal %d\n", signal);
  signal = sigsetjmp(shore, 1);
  if (!signal) return dive(0);
  printf("survived signal %d at the bottom of the stack\n", signal);
}
