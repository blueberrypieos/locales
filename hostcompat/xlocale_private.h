/*
 * SPDX-License-Identifier: BSD-2-Clause
 * Copyright (c) 2026 The Blueberry Pie OS Authors
 */
#ifndef PIE_HOST_XLOCALE_PRIVATE_H
#define PIE_HOST_XLOCALE_PRIVATE_H
#include <limits.h>
#include <locale.h>
#include "setlocale.h"
#include "timelocal.h"
typedef void (*__free_extra_t)(void *);
struct xlocale_refcounted {
	long retain_count;
	__free_extra_t destructor;
};
#define XLOCALE_DEF_VERSION_LEN 12
struct xlocale_component {
	struct xlocale_refcounted header;
	char locale[ENCODING_LEN + 1];
	char version[XLOCALE_DEF_VERSION_LEN];
};
struct xlocale_ldpart {
	struct xlocale_component header;
	char *buffer;
};
#endif
