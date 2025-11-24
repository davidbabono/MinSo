typedef long (*cos_syscall_fn)(int, long, long, long, long, long, long, long);

static cos_syscall_fn cos_syscall_ptr = 0;

void musl_register_syscall(cos_syscall_fn fn)
{
    cos_syscall_ptr = fn;
}

__attribute__((regparm(1))) long __musl_cos_syscall(int n,
                   long a1,long a2,long a3,long a4,long a5,long a6,long a7)
{
    if (!cos_syscall_ptr) return -38;  // ENOSYS
    return cos_syscall_ptr(n,a1,a2,a3,a4,a5,a6,a7);
}
