#pragma once
#include "decode.h"
#include "signals.h"

#define A (cpu.r[RDI])
#define B (cpu.r[RSI])
#define C (cpu.r[RDX])
#define D (cpu.r[R10])
#define E (cpu.r[R8])
#define F (cpu.r[R9])
#define CALL(name) static i64 call_##name(void)

enum { MAP_SHARED_OR_PRIVATE = 3, MAP_FIXED = 0x10, MAP_ANONYMOUS = 0x20, MAP_NEW = 0x100000, MOVE_MAY = 1, MOVE_FIXED = 2, SELF = 2 };
#define MOST_AT_ONCE (1ull << 35)
#define SECOND 1000000000ull

static u64 heap_start, heap_end;
static u32 started;

static u64 whole_pages(u64 size) { return (size + PAGE - 1) & ~(u64)(PAGE - 1); }
static int is_odd_address(u64 at) { return (at & (PAGE - 1)) != 0; }

static int is_covered(u64 start, u64 end) {
  for (u32 k = 0; k < ranges; k++) if (taken[k].start <= start && end <= taken[k].end) return 1;
  return 0;
}

static void fill_pages(u64 at, const u8 *from, u64 size) {
  while (size) {
    Entry *e = walk(at, 1);
    u32 part = within(at, size);
    if (!frame_of(*e)) *e |= (Entry)frame();
    copy(frame_of(*e) + (at & (PAGE - 1)), from, part);
    at += part, from += part, size -= part;
  }
}

static i64 choose_place(u64 at, u64 size, u64 flags) {
  if (flags & (MAP_FIXED | MAP_NEW)) {
    if (is_odd_address(at) || at + size > EDGE || at + size < at) return -EINVAL;
    if (at < FLOOR) return -EPERM;
    return flags & MAP_NEW && !is_free(at, at + size) ? -EEXIST : (i64)at;
  }
  at = whole_pages(at);
  if (at >= FLOOR && at < SKY && at + size <= SKY && is_free(at, at + size)) return at;
  at = hole(size);
  return at ? (i64)at : -ENOMEM;
}

CALL(mmap) {
  u64 size = whole_pages(B);
  Handle *h = D & MAP_ANONYMOUS ? 0 : handle_of((u32)E);
  if (!B || is_odd_address(F) || !(D & MAP_SHARED_OR_PRIVATE)) return -EINVAL;
  if (!(D & MAP_ANONYMOUS) && !h) return -EBADF;
  if (h && h->node->kind != ORDINARY && h->node->kind != ZEROS) return -EACCES;
  if (size > MOST_AT_ONCE || size < B) return -ENOMEM;
  i64 at = choose_place(A, size, D);
  if (at < 0) return at;
  map(at, at + size, C & 7);
  if (h && F < h->node->size) fill_pages(at, h->node->data + F, LEAST(size, h->node->size - F));
  return at;
}

CALL(mprotect) {
  u64 size = whole_pages(B);
  if (is_odd_address(A)) return -EINVAL;
  if (!size) return 0;
  if (!is_covered(A, A + size)) return -ENOMEM;
  each_page(A, A + size, 0, guard_page, C & 7);
  freshen();
  return 0;
}

CALL(munmap) {
  u64 size = whole_pages(B);
  if (is_odd_address(A) || !size || A + size > EDGE || A + size < A) return -EINVAL;
  unmap(A, A + size);
  return 0;
}

static i64 move_to(u64 from, u64 to, u64 old, u64 size, int flags) {
  map(to, to + size, flags);
  each_page(to, to + old, 0, set_page, 0);
  move_pages(from, to, old);
  take(to, to + size);
  return to;
}

CALL(mremap) {
  u64 old = whole_pages(B), size = whole_pages(C);
  if (is_odd_address(A) || !size || !old) return -EINVAL;
  if (!is_covered(A, A + old)) return -EFAULT;
  int flags = *walk(A + old - PAGE, 0) & (READ | WRITE | EXECUTE);
  if (size > MOST_AT_ONCE) return -ENOMEM;
  if (D & MOVE_FIXED) {
    if (is_odd_address(E) || E < FLOOR || E + size > EDGE) return -EINVAL;
    if (old > size) unmap(A + size, A + old);
    return move_to(A, E, LEAST(old, size), size, flags);
  }
  if (size < old) unmap(A + size, A + old);
  if (size <= old) return A;
  if (is_free(A + old, A + size) && A + size <= SKY) return map(A + old, A + size, flags), A;
  if (!(D & MOVE_MAY)) return -ENOMEM;
  u64 to = hole(size);
  return to ? move_to(A, to, old, size, flags) : -ENOMEM;
}

CALL(madvise) {
  u64 size = whole_pages(B);
  if (is_odd_address(A)) return -EINVAL;
  if (!size) return 0;
  if (!is_covered(A, A + size)) return -ENOMEM;
  if (C == 4) each_page(A, A + size, 0, wipe_page, 0), freshen();
  return 0;
}

CALL(brk) {
  u64 now_at = whole_pages(heap_end), to = whole_pages(A);
  if (A < heap_start || A > heap_start + MOST_AT_ONCE) return heap_end;
  if (to > now_at && !is_free(now_at, to)) return heap_end;
  if (to > now_at) map(now_at, to, READ | WRITE);
  if (to < now_at) unmap(to, now_at);
  return heap_end = A;
}

CALL(read) { return read_handle(handle_of(A), B, C); }
CALL(write) { return write_handle(handle_of(A), B, C); }
CALL(lseek) { return seek_handle(handle_of(A), B, C); }
CALL(close) { return close_number(A); }
CALL(open) { return open_path(HERE, A, (u32)B); }
CALL(openat) { return open_path((int)A, B, (u32)C); }
CALL(creat) { return open_path(HERE, A, O_CREATE | O_EMPTY | O_WRITE); }

typedef i64 (*Transfer)(Handle *h, u64 at, u64 size);

static i64 at_offset(Transfer run, u64 number, u64 at, u64 size, u64 offset) {
  Handle *h = handle_of(number);
  if (!h) return -EBADF;
  if (h->node->kind >= INPUT && h->node->kind <= ERRORS) return -ESPIPE;
  u64 before = h->at;
  h->at = offset;
  i64 done = run(h, at, size);
  h->at = before;
  return done;
}

CALL(pread) { return at_offset(read_handle, A, B, C, D); }
CALL(pwrite) { return at_offset(write_handle, A, B, C, D); }

static i64 each_part(Transfer run) {
  Handle *h = handle_of(A);
  i64 total = 0;
  if (!h) return -EBADF;
  if (C > 1024) return -EINVAL;
  for (u64 k = 0; k < C; k++) {
    u64 part[2];
    if (!copy_in(part, B + k * 16, 16)) return -EFAULT;
    i64 done = part[1] ? run(h, part[0], part[1]) : 0;
    if (done < 0) return total ? total : done;
    total += done;
    if ((u64)done < part[1]) break;
  }
  return total;
}

CALL(readv) { return each_part(read_handle); }
CALL(writev) { return each_part(write_handle); }

static char spot[PATH];

static Node *node_from(int base, u64 at, i64 *length) {
  *length = path_in(spot, base, at);
  return *length < 0 ? 0 : node_at(spot, (u32)*length);
}

static i64 describe_path(int base, u64 at, u64 to) {
  i64 length;
  Node *n = node_from(base, at, &length);
  return n ? describe(n, to) : length < 0 ? length : -ENOENT;
}

static i64 describe_number(u64 number, u64 to) {
  Handle *h = handle_of(number);
  return h ? describe(h->node, to) : -EBADF;
}

static int is_blank(u64 at) {
  u8 first = 0;
  return !at || (copy_in(&first, at, 1) && !first);
}

CALL(stat) { return describe_path(HERE, A, B); }
CALL(fstat) { return describe_number(A, B); }
CALL(fstatat) { return D & 0x1000 && is_blank(B) ? describe_number(A, C) : describe_path((int)A, B, C); }

CALL(statx) {
  i64 length;
  if (C & 0x1000 && is_blank(B)) {
    Handle *h = handle_of(A);
    return h ? describe_more(h->node, E) : -EBADF;
  }
  Node *n = node_from((int)A, B, &length);
  return n ? describe_more(n, E) : length < 0 ? length : -ENOENT;
}

static i64 reach_path(int base, u64 at) {
  i64 length;
  return node_from(base, at, &length) ? 0 : length < 0 ? length : -ENOENT;
}

CALL(access) { return reach_path(HERE, A); }
CALL(faccessat) { return reach_path((int)A, B); }

static i64 read_link(int base, u64 at, u64 to, u64 size) {
  static const char self[] = "proc/self/exe";
  i64 length = path_in(spot, base, at);
  if (length < 0) return length;
  if (length != sizeof self - 1 || !same_text(spot, self, sizeof self - 1)) return find(spot, (u32)length) ? -EINVAL : -ENOENT;
  Node *n = find(self, sizeof self - 1);
  char out[PATH + 1] = "/";
  copy(out + 1, n->data, n->size);
  size = LEAST(size, n->size + 1);
  return copy_out(to, out, size) ? (i64)size : -EFAULT;
}

CALL(readlink) { return read_link(HERE, A, B, C); }
CALL(readlinkat) { return read_link((int)A, B, C, D); }
CALL(getdents) { return list_folder(handle_of(A), B, C); }

CALL(getcwd) {
  char out[PATH + 2] = "/";
  copy(out + 1, folder, folder_length);
  if (B < folder_length + 2u) return -ERANGE;
  return copy_out(A, out, folder_length + 2) ? folder_length + 2 : -EFAULT;
}

static i64 enter_folder(const Node *n) {
  if (n->kind != FOLDER) return -ENOTDIR;
  copy(folder, n->name, n->length);
  folder_length = n->length;
  return 0;
}

CALL(chdir) {
  i64 length;
  Node *n = node_from(HERE, A, &length);
  return n ? enter_folder(n) : length < 0 ? length : -ENOENT;
}

CALL(fchdir) { Handle *h = handle_of(A); return h ? enter_folder(h->node) : -EBADF; }

static i64 make_folder(int base, u64 at) {
  i64 length;
  if (node_from(base, at, &length)) return -EEXIST;
  if (length < 0) return length;
  if (!find(spot, parent_length(spot, (u32)length))) return -ENOENT;
  return add_node(spot, (u32)length, FOLDER) ? 0 : -ENOSPC;
}

CALL(mkdir) { return make_folder(HERE, A); }
CALL(mkdirat) { return make_folder((int)A, B); }

static int has_children(const Node *of) {
  for (u32 k = 0; k < node_count; k++) if (is_child(of, &nodes[k])) return 1;
  return 0;
}

static i64 remove_path(int base, u64 at, int folder_wanted) {
  i64 length;
  Node *n = node_from(base, at, &length);
  if (!n) return length < 0 ? length : -ENOENT;
  if (folder_wanted && n->kind != FOLDER) return -ENOTDIR;
  if (!folder_wanted && n->kind == FOLDER) return -EISDIR;
  if (folder_wanted && has_children(n)) return -ENOTEMPTY;
  n->gone = 1;
  return 0;
}

CALL(unlink) { return remove_path(HERE, A, 0); }
CALL(rmdir) { return remove_path(HERE, A, 1); }
CALL(unlinkat) { return remove_path((int)A, B, C >> 9 & 1); }

static i64 rename_path(int from_base, u64 from, int to_base, u64 to) {
  i64 length;
  Node *n = node_from(from_base, from, &length);
  if (!n) return length < 0 ? length : -ENOENT;
  if (n->kind == FOLDER) return -EINVAL;
  Node *old = node_from(to_base, to, &length);
  if (length < 0) return length;
  if (old == n) return 0;
  if (old && old->kind == FOLDER) return -EISDIR;
  if (!find(spot, parent_length(spot, (u32)length))) return -ENOENT;
  if (old) old->gone = 1;
  n->name = (char *)claim_small((u32)length + 1);
  n->length = (u32)length;
  copy(n->name, spot, length);
  return 0;
}

CALL(rename) { return rename_path(HERE, A, HERE, B); }
CALL(renameat) { return rename_path((int)A, B, (int)C, D); }

static i64 resize(Node *n, u64 size) {
  if (n->kind != ORDINARY) return -EINVAL;
  if (!make_room(n, size)) return -ENOSPC;
  if (size > n->size) fill(n->data + n->size, 0, size - n->size);
  n->size = size;
  return 0;
}

CALL(ftruncate) { Handle *h = handle_of(A); return h ? resize(h->node, B) : -EBADF; }

CALL(truncate) {
  i64 length;
  Node *n = node_from(HERE, A, &length);
  return n ? resize(n, B) : length < 0 ? length : -ENOENT;
}

CALL(dup) { return share_number(A, free_number(0), 0); }
CALL(dup2) { return A == B ? (handle_of(A) ? (i64)A : -EBADF) : share_number(A, B, 0); }
CALL(dup3) { return A == B ? -EINVAL : share_number(A, B, C >> 19 & 1); }

CALL(fcntl) {
  Handle *h = handle_of(A);
  if (!h) return -EBADF;
  switch (B) {
    case 0: return share_number(A, free_number((u32)C), 0);
    case 1030: return share_number(A, free_number((u32)C), 1);
    case 1: return closing[A];
    case 2: return closing[A] = C & 1, 0;
    case 3: return h->flags;
    case 4: h->flags = (h->flags & 3) | ((u32)C & ~3u); return 0;
    case 5: case 6: case 7: return 0;
    default: return -EINVAL;
  }
}

CALL(ioctl) {
  Handle *h = handle_of(A);
  if (!h) return -EBADF;
  if (B == 0x5450 || B == 0x5451) return closing[A] = B & 1, 0;
  if (B != 0x541b) return -ENOTTY;
  u32 left = h->node->kind <= INPUT ? (u32)(h->node->size - *place_of(h)) : 0;
  return copy_out(C, &left, 4) ? 0 : -EFAULT;
}

CALL(poll) {
  i64 ready = 0;
  for (u64 k = 0; k < (u32)B; k++) {
    u32 item[2];
    if (!copy_in(item, A + k * 8, 8)) return -EFAULT;
    u32 answer = (i32)item[0] < 0 ? 0 : handle_of(item[0]) ? item[1] & 5 : 0x20;
    item[1] = (item[1] & 0xffff) | answer << 16;
    ready += answer != 0;
    if (!copy_out(A + k * 8, item, 8)) return -EFAULT;
  }
  return ready;
}

static i64 put_time(u64 at, u64 time, u32 unit) {
  u64 out[2] = { time / SECOND, time % SECOND / unit };
  return copy_out(at, out, 16) ? 0 : -EFAULT;
}

static u64 time_of(u64 id) {
  if (id == 0 || id == 5 || id == 11) return now(CALENDAR);
  return id == 2 || id == 3 ? now(STEADY) - skipped : now(STEADY);
}

CALL(clock_gettime) { return A > 11 ? -EINVAL : put_time(B, time_of(A), 1); }
CALL(clock_getres) { return A > 11 ? -EINVAL : B ? put_time(B, 1, 1) : 0; }
CALL(gettimeofday) { return A ? put_time(A, now(CALENDAR), 1000) : 0; }

CALL(time) {
  u64 seconds = now(CALENDAR) / SECOND;
  if (A && !copy_out(A, &seconds, 8)) return -EFAULT;
  return seconds;
}

static i64 skip_time(u64 at, int absolute, u64 clock) {
  u64 wanted[2];
  if (!copy_in(wanted, at, 16)) return -EFAULT;
  if (wanted[1] >= SECOND || wanted[0] >> 32) return -EINVAL;
  u64 time = wanted[0] * SECOND + wanted[1], today = time_of(clock);
  if (!absolute) skipped += time;
  else if (time > today) skipped += time - today;
  return 0;
}

CALL(nanosleep) { return skip_time(A, 0, 1); }
CALL(clock_nanosleep) { return skip_time(C, B & 1, A); }

CALL(futex) {
  u32 value, kind = B & 127;
  if (kind != 0 && kind != 9) return kind == 1 || kind == 10 ? 0 : -ENOSYS;
  if (!copy_in(&value, A, 4)) return -EFAULT;
  if (value != (u32)C) return -EAGAIN;
  if (!D) finish(128 + SIGKILL, SIGKILL);
  i64 failed = skip_time(D, kind == 9, B & 256 ? 0 : 1);
  return failed ? failed : -ETIMEDOUT;
}

CALL(sigaction) {
  if (!A || A >= SIGNALS || D != 8) return -EINVAL;
  if (C && !copy_out(C, &actions[A], sizeof(Action))) return -EFAULT;
  if (!B) return 0;
  if (A == SIGKILL || A == SIGSTOP) return -EINVAL;
  return copy_in(&actions[A], B, sizeof(Action)) ? 0 : -EFAULT;
}

CALL(sigprocmask) {
  u64 set = 0, before = blocked;
  if (D != 8) return -EINVAL;
  if (B && !copy_in(&set, B, 8)) return -EFAULT;
  if (B && A > 2) return -EINVAL;
  if (B) blocked = A == 0 ? blocked | set : A == 1 ? blocked & ~set : set;
  blocked &= ~(bit_of(SIGKILL) | bit_of(SIGSTOP));
  return C && !copy_out(C, &before, 8) ? -EFAULT : 0;
}

CALL(sigpending) { return copy_out(A, &pending, 8) ? 0 : -EFAULT; }
CALL(sigreturn) { return come_back(); }

CALL(sigaltstack) {
  u64 old[3] = { spare_stack.base, spare_stack.size ? is_aboard(cpu.r[RSP]) : DISABLED, spare_stack.size }, fresh_stack[3];
  if (A && !copy_in(fresh_stack, A, 24)) return -EFAULT;
  if (B && !copy_out(B, old, 24)) return -EFAULT;
  if (!A) return 0;
  if (is_aboard(cpu.r[RSP])) return -EPERM;
  int off = (u32)fresh_stack[1] & DISABLED;
  if (!off && fresh_stack[2] < 2048) return -ENOMEM;
  spare_stack.base = off ? 0 : fresh_stack[0];
  spare_stack.size = off ? 0 : fresh_stack[2];
  return 0;
}

static i64 send(u64 to, u64 signal, int code) {
  if (signal >= SIGNALS) return -EINVAL;
  if ((i32)to != SELF && (i32)to != 0 && (i32)to != -SELF) return -ESRCH;
  if (signal) send_self((int)signal, code);
  return 0;
}

CALL(kill) { return send(A, B, 0); }
CALL(tkill) { return send(A, B, -6); }
CALL(tgkill) { return send(B, C, -6); }

CALL(exit) { finish((i32)(A & 255), 0); }
CALL(getpid) { return SELF; }
CALL(getppid) { return 1; }
CALL(zero) { return 0; }
CALL(missing) { return -ENOSYS; }
CALL(no_child) { return -ECHILD; }
CALL(no_thread) { return -EAGAIN; }
CALL(no_socket) { return -EAFNOSUPPORT; }
CALL(umask) { return 022; }
CALL(getrandom) { return read_noise(A, B, 1); }

CALL(arch_prctl) {
  switch (A) {
    case 0x1001: cpu.r[GS] = B; return 0;
    case 0x1002: cpu.r[FS] = B; return 0;
    case 0x1003: return copy_out(B, &cpu.r[FS], 8) ? 0 : -EFAULT;
    case 0x1004: return copy_out(B, &cpu.r[GS], 8) ? 0 : -EFAULT;
    default: return -EINVAL;
  }
}

static i64 put_limit(u64 which, u64 at) {
  u64 out[2] = { which == 3 ? 8 << 20 : which == 7 ? HANDLES : which == 4 ? 0 : ~0ull, which == 7 ? HANDLES : ~0ull };
  if (which > 15) return -EINVAL;
  return !at || copy_out(at, out, 16) ? 0 : -EFAULT;
}

CALL(getrlimit) { return put_limit(A, B); }
CALL(prlimit) { return put_limit(B, D); }

CALL(uname) {
  static const char *const words[6] = { "Linux", "machine", "6.1.0", "#1 SMP", "x86_64", "(none)" };
  char out[6][65] = { 0 };
  for (int k = 0; k < 6; k++) for (int n = 0; words[k][n]; n++) out[k][n] = words[k][n];
  return copy_out(A, out, sizeof out) ? 0 : -EFAULT;
}

CALL(sysinfo) {
  u64 out[14] = { (now(STEADY) - started) / SECOND, 0, 0, 0, 2ull << 30, 3ull << 29 };
  out[10] = 1;
  out[13] = 1;
  return copy_out(A, out, 112) ? 0 : -EFAULT;
}

CALL(getrusage) {
  u64 out[18] = { 0 };
  u64 spent = time_of(2);
  out[0] = spent / SECOND;
  out[1] = spent % SECOND / 1000;
  out[4] = 4096;
  return copy_out(B, out, sizeof out) ? 0 : -EFAULT;
}

CALL(times) {
  u64 ticks = time_of(2) / (SECOND / 100), out[4] = { ticks };
  return !A || copy_out(A, out, sizeof out) ? (i64)ticks : -EFAULT;
}

CALL(getaffinity) { u64 one = 1; return B < 8 ? -EINVAL : copy_out(C, &one, 8) ? 8 : -EFAULT; }

CALL(getcpu) {
  u32 none = 0;
  if ((A && !copy_out(A, &none, 4)) || (B && !copy_out(B, &none, 4))) return -EFAULT;
  return 0;
}

CALL(three_ids) {
  u32 id = 0;
  return copy_out(A, &id, 4) && copy_out(B, &id, 4) && copy_out(C, &id, 4) ? 0 : -EFAULT;
}

typedef i64 (*Call)(void);
static const Call calls[] = {
  [0] = call_read, [1] = call_write, [2] = call_open, [3] = call_close, [4] = call_stat, [5] = call_fstat, [6] = call_stat, [7] = call_poll,
  [8] = call_lseek, [9] = call_mmap, [10] = call_mprotect, [11] = call_munmap, [12] = call_brk, [13] = call_sigaction, [14] = call_sigprocmask, [15] = call_sigreturn,
  [16] = call_ioctl, [17] = call_pread, [18] = call_pwrite, [19] = call_readv, [20] = call_writev, [21] = call_access, [24] = call_zero, [25] = call_mremap,
  [26] = call_zero, [28] = call_madvise, [32] = call_dup, [33] = call_dup2, [35] = call_nanosleep, [39] = call_getpid, [41] = call_no_socket, [53] = call_no_socket,
  [56] = call_no_thread, [57] = call_no_thread, [58] = call_no_thread, [59] = call_missing, [60] = call_exit, [61] = call_no_child, [62] = call_kill, [63] = call_uname,
  [72] = call_fcntl, [73] = call_zero, [74] = call_zero, [75] = call_zero, [76] = call_truncate, [77] = call_ftruncate, [79] = call_getcwd, [80] = call_chdir,
  [81] = call_fchdir, [82] = call_rename, [83] = call_mkdir, [84] = call_rmdir, [85] = call_creat, [87] = call_unlink, [89] = call_readlink, [90] = call_access,
  [91] = call_zero, [92] = call_access, [93] = call_zero, [94] = call_access, [95] = call_umask, [96] = call_gettimeofday, [97] = call_getrlimit, [98] = call_getrusage,
  [99] = call_sysinfo, [100] = call_times, [102] = call_zero, [104] = call_zero, [105] = call_zero, [106] = call_zero, [107] = call_zero, [108] = call_zero, [109] = call_zero,
  [110] = call_getppid, [111] = call_getpid, [112] = call_getpid, [115] = call_zero, [118] = call_three_ids, [120] = call_three_ids, [121] = call_getpid, [124] = call_getpid, [127] = call_sigpending,
  [131] = call_sigaltstack, [140] = call_zero, [141] = call_zero, [144] = call_zero, [145] = call_zero, [149] = call_zero, [150] = call_zero, [151] = call_zero, [152] = call_zero, [157] = call_zero, [158] = call_arch_prctl,
  [160] = call_zero, [186] = call_getpid, [200] = call_tkill, [201] = call_time, [202] = call_futex, [203] = call_zero, [204] = call_getaffinity, [217] = call_getdents,
  [218] = call_getpid, [221] = call_zero, [228] = call_clock_gettime, [229] = call_clock_getres, [230] = call_clock_nanosleep, [231] = call_exit, [234] = call_tgkill, [247] = call_no_child,
  [257] = call_openat, [258] = call_mkdirat, [262] = call_fstatat, [263] = call_unlinkat, [264] = call_renameat, [267] = call_readlinkat, [268] = call_faccessat, [269] = call_faccessat,
  [271] = call_poll, [273] = call_zero, [292] = call_dup3, [302] = call_prlimit, [309] = call_getcpu, [316] = call_renameat, [318] = call_getrandom, [332] = call_statx,
  [439] = call_faccessat,
};

HANDLER(system_call) {
  u64 number = cpu.r[RAX], before = changes;
  cpu.r[RCX] = i->next;
  cpu.r[R11] = all_flags();
  cpu.rip = i->next;
  Call run = number < COUNT(calls) ? calls[number] : 0;
  cpu.r[RAX] = run ? run() : -ENOSYS;
  if (pending & ~blocked && !deliver_waiting()) leave(ENDED);
  return before == changes && cpu.rip == i->next ? i + 1 : go(cpu.rip);
}

#undef A
#undef B
#undef C
#undef D
#undef E
#undef F
