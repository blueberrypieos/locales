# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 The Blueberry Pie OS Authors
#
# usage: make O=OBJDIR SDK=SDKROOT DESTDIR=ROOT [HOSTCC=cc] [YACC='bison -y'] all install

O       ?= obj
HOSTCC  ?= cc
ifeq ($(origin YACC),default)
YACC    := bison -y
endif
FBSD    := src/freebsd-src
LDEF    := src/adv_cmds/localedef
HOST    := $(O)/host
LDEF_SRCS := scanner charmap collate ctype localedef messages monetary numeric time wide

all: $(O)/.made

$(HOST)/localedef: $(LDEF)/parser.y $(addprefix $(LDEF)/,$(addsuffix .c,$(LDEF_SRCS))) $(wildcard hostcompat/*.h hostcompat/*/*.h)
	@test -n "$(SDK)" || { echo "SDK is not set" >&2; exit 1; }
	rm -rf $(HOST)
	mkdir -p $(HOST)/src/sys $(HOST)/src/libc $(HOST)/include $(HOST)/o
	cp $(LDEF)/*.c $(LDEF)/*.h $(HOST)/src/
	cp $(LDEF)/sys/*.h $(HOST)/src/sys/
	cp $(filter-out %/xlocale_private.h,$(wildcard $(LDEF)/libc/*.h)) hostcompat/xlocale_private.h $(HOST)/src/libc/
	cp -a hostcompat/. $(HOST)/include/
	grep '^#define[[:space:]]_CTYPE_[A-Z0-9]*[[:space:]]' $(SDK)/usr/include/_ctype.h > $(HOST)/include/_ctype.h
	sed -i -e 's/^\tfa = NULL;/\tmemset(\&fa, 0, sizeof(fa));/' \
		-e 's/^\tsa = NULL;/\tmemset(\&sa, 0, sizeof(sa));/' \
		-e 's/^\tif (sa != NULL)$$/\tif (1)/' -e 's/^\tif (fa != NULL)$$/\tif (1)/' \
		$(HOST)/src/localedef.c
	cd $(HOST)/src && $(YACC) -d -o parser.c $(CURDIR)/$(LDEF)/parser.y
	set -e; for f in $(LDEF_SRCS) parser; do \
		$(HOSTCC) -c -O2 -Wno-incompatible-pointer-types -D_GNU_SOURCE -D__APPLE__ -include $(HOST)/include/hostcompat.h \
			-I$(HOST)/include -I$(HOST)/src/libc -I$(HOST)/src $(HOST)/src/$$f.c \
			-o $(HOST)/o/$$f.o; \
	done
	$(HOSTCC) $(HOST)/o/*.o -o $@

$(O)/.made: $(HOST)/localedef mklocales.py
	rm -rf $(O)/locale
	python3 mklocales.py $(HOST)/localedef $(FBSD)/share $(FBSD)/tools/tools/locale/etc/final-maps $(O)/locale
	touch $@

install: all
	rm -rf $(DESTDIR)/usr/share/locale
	install -d $(DESTDIR)/usr/share/locale
	cd $(O)/locale && tar -cf - . | tar -xf - -C $(DESTDIR)/usr/share/locale

clean:
	rm -rf $(O)

.PHONY: all install clean
