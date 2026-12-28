CC ?= cc
PYTHON ?= python3
BUILD := build/host
NATIVE := native/backend.c native/egl.c native/dispatch.c native/gl_forward.c native/gl_legacy_forward.c native/gl_state.c native/gl_compat.c native/vertex.c native/shader.c native/convert.c native/index.c native/legacy.c
LEGACY := $(wildcard third_party/gl4es/src/gl/*.c third_party/gl4es/src/gl/wrap/*.c third_party/gl4es/src/gl/math/*.c) third_party/gl4es/src/glx/hardext.c
CFLAGS ?= -O3 -g -fomit-frame-pointer
COMMON := -std=c11 -fPIC -fvisibility=hidden -Wall -Wextra -Werror -Wno-unused-parameter -Wno-unused-function -Wno-misleading-indentation -I native
LEGACY_FLAGS := -std=gnu11 -fPIC -fvisibility=hidden -O3 -fomit-frame-pointer -w -DSENTRIX_LEGACY -DNO_LOADER -DNO_INIT_CONSTRUCTOR -DNOEGL -DNOX11 -DNO_GBM -DDEFAULT_ES=2 -I third_party/gl4es/include -I third_party/gl4es/src

.PHONY: all test clean android package verify
all: $(BUILD)/libsentrix.so $(BUILD)/libsentrix_legacy.so

native/gl_forward.c native/gl_legacy_forward.c &: native/gl_functions.tsv native/gl_legacy_functions.tsv tools/generate_gl.py
	$(PYTHON) tools/generate_gl.py

$(BUILD)/libsentrix.so: $(NATIVE) native/*.h
	@mkdir -p $(BUILD)
	$(CC) $(COMMON) $(CFLAGS) -pthread -shared -Wl,-soname,libsentrix.so $(NATIVE) -ldl -o $@

$(BUILD)/libsentrix_legacy.so: $(LEGACY) third_party/gl4es/version.h third_party/gl4es/src/gl/loader.h
	@mkdir -p $(BUILD)
	$(CC) $(LEGACY_FLAGS) -shared -Wl,-soname,libsentrix_legacy.so $(LEGACY) -ldl -lm -o $@

$(BUILD)/shader_tests: tests/shader_tests.c $(NATIVE) native/*.h
	@mkdir -p $(BUILD)
	$(CC) $(COMMON) $(CFLAGS) -pthread tests/shader_tests.c $(NATIVE) -ldl -o $@

$(BUILD)/renderer_tests: tests/renderer_tests.c $(BUILD)/libsentrix.so $(BUILD)/libmock.so $(BUILD)/libsentrix_legacy.so
	@mkdir -p $(BUILD)
	$(CC) -std=c11 -Wall -Wextra -Werror -I native tests/renderer_tests.c -ldl -o $@

$(BUILD)/legacy_tests: tests/legacy_tests.c $(BUILD)/libsentrix.so $(BUILD)/libmock.so $(BUILD)/libsentrix_legacy.so
	@mkdir -p $(BUILD)
	$(CC) -std=c11 -Wall -Wextra -Werror -I native tests/legacy_tests.c -ldl -o $@

$(BUILD)/libmock.so: tests/mock_backend.c native/gl.h native/egl.h
	@mkdir -p $(BUILD)
	$(CC) -std=c11 -fPIC -Wall -Wextra -Werror -Wno-unused-parameter -I native -shared tests/mock_backend.c -o $@

test: $(BUILD)/shader_tests $(BUILD)/renderer_tests $(BUILD)/legacy_tests $(BUILD)/libsentrix_legacy.so
	$(PYTHON) tools/generate_gl.py --check
	$(BUILD)/shader_tests
	$(BUILD)/renderer_tests $(BUILD)/libsentrix.so $(BUILD)/libmock.so
	$(BUILD)/legacy_tests $(BUILD)/libsentrix.so $(BUILD)/libmock.so
	$(PYTHON) -m unittest discover -s tests -p 'test_*.py'

android:
	$(PYTHON) tools/build_android.py native

package:
	$(PYTHON) tools/build_android.py apk

verify:
	$(PYTHON) tools/build_android.py verify

clean:
	rm -rf build
