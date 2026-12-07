# libvlccore links the libiconv overlay; record its GNU linker map for the
# exact-member check in verify-upstream-codec-links.py.
upstream_codec_libdir = /work/upstream-codecs-1.1.1/prefix/lib
libvlccore.la: $(upstream_codec_libdir)/libiconv.a $(lastword $(MAKEFILE_LIST))
libvlccore.la: LDFLAGS += -Wl,-Map,/work/upstream-codecs-1.1.1/link-maps/vlccore.map
