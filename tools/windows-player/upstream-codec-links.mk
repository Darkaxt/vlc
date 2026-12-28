# Exact current release dependency files force relinking when an archive changes.
upstream_codec_libdir = /work/upstream-codecs-1.1.1/prefix/lib
upstream_codec_maps = /work/upstream-codecs-1.1.1/link-maps
upstream_codec_recipe := $(lastword $(MAKEFILE_LIST))
# Automake has already expanded its *_DEPENDENCIES into target prerequisites
# before this second makefile is read. Add real target prerequisites here.
libmpg123_plugin.la: $(upstream_codec_libdir)/libmpg123.a $(upstream_codec_recipe)
libzvbi_plugin.la: $(upstream_codec_libdir)/libzvbi.a $(upstream_codec_recipe)
libaom_plugin.la: $(upstream_codec_libdir)/libaom.a $(upstream_codec_recipe)
libmad_plugin.la: $(upstream_codec_libdir)/libmad.a $(upstream_codec_recipe)
libarchive_plugin.la: $(upstream_codec_libdir)/libarchive.a $(upstream_codec_recipe)
libmkv_plugin.la: $(upstream_codec_libdir)/libebml.a $(upstream_codec_libdir)/libmatroska.a $(upstream_codec_recipe)
libnfs_plugin.la: $(upstream_codec_libdir)/libnfs.a $(upstream_codec_recipe)
libdav1d_plugin.la: $(upstream_codec_libdir)/libdav1d.a $(upstream_codec_recipe)
libgme_plugin.la: $(upstream_codec_libdir)/libgme.a $(upstream_codec_recipe)
# Multi-consumer overlays (1.1.18): every module that links the archive relinks.
libaribcaption_plugin.la liblibbluray_plugin.la: $(upstream_codec_libdir)/libfreetype.a $(upstream_codec_recipe)
libfreetype_plugin.la libskins2_plugin.la: $(upstream_codec_libdir)/libfreetype.a $(upstream_codec_libdir)/libfribidi.a $(upstream_codec_recipe)
liblibass_plugin.la: $(upstream_codec_libdir)/libfreetype.a $(upstream_codec_libdir)/libfribidi.a $(upstream_codec_libdir)/libiconv.a $(upstream_codec_recipe)
libzvbi_plugin.la: $(upstream_codec_libdir)/libiconv.a
libavcodec_plugin.la: $(upstream_codec_libdir)/libavcodec.a $(upstream_codec_libdir)/libavformat.a $(upstream_codec_libdir)/libavutil.a $(upstream_codec_libdir)/libswresample.a $(upstream_codec_recipe)
libswscale_plugin.la: $(upstream_codec_libdir)/libswscale.a $(upstream_codec_libdir)/libavutil.a $(upstream_codec_recipe)
libpostproc_plugin.la libsoxr_plugin.la libstream_out_chromaprint_plugin.la: $(upstream_codec_libdir)/libavutil.a $(upstream_codec_recipe)
# 1.1.19: librist links the RIST access and access-output modules.
librist_plugin.la libaccess_output_rist_plugin.la: $(upstream_codec_libdir)/librist.a $(upstream_codec_recipe)
# 1.1.20: mysofa links spatialaudio (through the SDK libspatialaudio).
libspatialaudio_plugin.la: $(upstream_codec_libdir)/libmysofa.a $(upstream_codec_recipe)
# 1.1.21: libplacebo links the GPU renderers and OpenGL scalers; glslang its Vulkan one.
upstream_placebo = $(upstream_codec_libdir)/libplacebo.a $(upstream_codec_recipe)
libplacebo_utils.la libplacebo_plugin.la libplacebo_gl_plugin.la libglsampler_builtin_plugin.la libpl_scale_plugin.la: $(upstream_placebo)
libplacebo_vk_plugin.la: $(upstream_placebo) $(upstream_codec_libdir)/libglslang.a $(upstream_codec_libdir)/libglslang-default-resource-limits.a
# Qt is built explicitly by build-player.sh. Build the flat module graph in
# this make process: recursive "all" discards the extra -f makefile arguments.
all-am: $(BUILT_SOURCES)
# Every generated LINK variant consumes LDFLAGS. MAD uses generic LINK and
# ignores libmad_plugin_la_LDFLAGS, unlike the three per-target link recipes.
libmpg123_plugin.la: LDFLAGS += -Wl,-Map,$(upstream_codec_maps)/mpg123.map
libzvbi_plugin.la: LDFLAGS += -Wl,-Map,$(upstream_codec_maps)/zvbi.map
libaom_plugin.la: LDFLAGS += -Wl,-Map,$(upstream_codec_maps)/aom.map
libmad_plugin.la: LDFLAGS += -Wl,-Map,$(upstream_codec_maps)/mad.map
libarchive_plugin.la: LDFLAGS += -Wl,-Map,$(upstream_codec_maps)/archive.map
libmkv_plugin.la: LDFLAGS += -Wl,-Map,$(upstream_codec_maps)/mkv.map
libnfs_plugin.la: LDFLAGS += -Wl,-Map,$(upstream_codec_maps)/nfs.map
libdav1d_plugin.la: LDFLAGS += -Wl,-Map,$(upstream_codec_maps)/dav1d.map
librist_plugin.la: LDFLAGS += -Wl,-Map,$(upstream_codec_maps)/rist.map
libaccess_output_rist_plugin.la: LDFLAGS += -Wl,-Map,$(upstream_codec_maps)/access_output_rist.map
libspatialaudio_plugin.la: LDFLAGS += -Wl,-Map,$(upstream_codec_maps)/spatialaudio.map
libplacebo_plugin.la: LDFLAGS += -Wl,-Map,$(upstream_codec_maps)/placebo.map
libplacebo_vk_plugin.la: LDFLAGS += -Wl,-Map,$(upstream_codec_maps)/placebo_vk.map
libplacebo_gl_plugin.la: LDFLAGS += -Wl,-Map,$(upstream_codec_maps)/placebo_gl.map
libglsampler_builtin_plugin.la: LDFLAGS += -Wl,-Map,$(upstream_codec_maps)/glsampler_builtin.map
libpl_scale_plugin.la: LDFLAGS += -Wl,-Map,$(upstream_codec_maps)/pl_scale.map
# libmad's configure probe uses --with-mad; the link itself also binds the archive.
MAD_LIBS = $(upstream_codec_libdir)/libmad.a

# Preserve the baseline's static GCC exception-runtime correction when the full
# module cohort is rebuilt. Explicit -lgcc_s defeats global -static-libgcc.
SRT_LIBS := $(subst -lgcc_s,-lgcc_eh,$(SRT_LIBS))
LIBS_x265 := $(subst -lgcc_s,-lgcc_eh,$(LIBS_x265))
LIBS_gme := $(subst -lgcc_s,-lgcc_eh,$(LIBS_gme))
libaccess_srt_plugin.la libaccess_output_srt_plugin.la libx265_plugin.la libgme_plugin.la: $(upstream_codec_recipe)
