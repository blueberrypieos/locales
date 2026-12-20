/*
 * SPDX-License-Identifier: BSD-2-Clause
 * Copyright (c) 2026 The Blueberry Pie OS Authors
 */
#include <stddef.h>
#include <stdint.h>
#include <endian.h>
#include <sys/types.h>
#include <sys/cdefs.h>
#define __printflike(a, b) __attribute__((format(printf, a, b)))
#define __dead2 __attribute__((noreturn))
#define __unused __attribute__((unused))
#define __FBSDID(x)
#define __DECONST(type, var) ((type)(uintptr_t)(const void *)(var))
#define COLL_WEIGHTS_MAX 10
typedef wchar_t __darwin_wchar_t;
#define _PATH_LOCALE "/usr/share/locale"
#define POSIX_SPAWN_CLOEXEC_DEFAULT 0
