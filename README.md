# locales

The locale data in /usr/share/locale: character types, collation, and
number, money, time and message formats for 194 locales, among them
C.UTF-8 and en_US.UTF-8. UTF-8 is also a name for C.UTF-8's character
types.

The data is made from FreeBSD's locale definitions in src/freebsd-src by
the localedef in src/adv_cmds/localedef. localedef is built for the build
machine and run there. mklocales.py makes every locale FreeBSD's
share/*def Makefiles list, as FreeBSD's build does, except
hi_IN.ISCII-DEV. Five locales lack a category in those Makefiles.
mklocales.py links it to the data their UTF-8 forms use. The build fails
if a locale lacks a category. hostcompat/ holds the definitions
localedef needs to build on Linux.

    make O=OBJDIR SDK=SDKROOT DESTDIR=ROOT install
