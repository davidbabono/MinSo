# config.py

import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

CUSTOM_LD = os.path.join(BASE_DIR, "test/test05/link/comp_x86_64.ld")


# List of component object files (input)
COMPONENTS = [
    {
        "name": "capmgr.simple.global.capmgr",
        "path": "/home/gwu-sys-lab/Desktop/01Research/09composite_curr/composite/system_binaries/cos_build-test80/global.capmgr"
    },
    {
        "name": "sched.pfprr_quantum_static.global.sched",
        "path": "/home/gwu-sys-lab/Desktop/01Research/09composite_curr/composite/system_binaries/cos_build-test80/global.sched"
    },
    {
        "name": "chanmgr.simple.global.chanmgr",
        "path": "/home/gwu-sys-lab/Desktop/01Research/09composite_curr/composite/system_binaries/cos_build-test80/global.chanmgr"
    },
    {
        "name": "evt.evtmgr.global.evtmgr",
        "path": "/home/gwu-sys-lab/Desktop/01Research/09composite_curr/composite/system_binaries/cos_build-test80/global.evtmgr"
    },
    {
        "name": "netmgr.lwip.global.netmgr",
        "path": "/home/gwu-sys-lab/Desktop/01Research/09composite_curr/composite/system_binaries/cos_build-test80/global.netmgr"
    },
    {
        "name": "nicmgr.dummy.global.nicmgr",
        "path": "/home/gwu-sys-lab/Desktop/01Research/09composite_curr/composite/system_binaries/cos_build-test80/global.nicmgr"
    },
    {
        "name": "sod.canny_edge_detection.global.edgedetect",
        "path": "/home/gwu-sys-lab/Desktop/01Research/09composite_curr/composite/system_binaries/cos_build-test80/global.edgedetect"
    },
    {
        "name": "sod.resize_image.global.imgresize",
        "path": "/home/gwu-sys-lab/Desktop/01Research/09composite_curr/composite/system_binaries/cos_build-test80/global.imgresize"
    },
    {
        "name": "sod.rotate_image.global.imgrotate",
        "path": "/home/gwu-sys-lab/Desktop/01Research/09composite_curr/composite/system_binaries/cos_build-test80/global.imgrotate"
    },
    {
        "name": "sod.license_plate_detection.global.platedetect",
        "path": "/home/gwu-sys-lab/Desktop/01Research/09composite_curr/composite/system_binaries/cos_build-test80/global.platedetect"
    }
]

# List of original shared/static libraries to shrink
# Each entry includes:
# - name: logical name used during resolution
# - path: output folder for shrunk shared library
# - archive: path to the .a static library
# - object: path to the merged .o to be generated from .a
SHARED_LIBRARIES = [
    {
        "name": "libprotdom.so",
        "path": os.path.join(BASE_DIR, "test/test05/libs/01protdom/"),
        "archive": os.path.join(BASE_DIR, "test/test05/libs/01protdom/libprotdom_pic.a"),
        "object": os.path.join(BASE_DIR, "test/test05/libs/01protdom/libprotdom_custom.o")
    },
    {
        "name": "libc.so",
        "path": os.path.join(BASE_DIR, "test/test05/libs/02musl-libc/"),
        "archive": os.path.join(BASE_DIR, "test/test05/libs/02musl-libc/libc.a"),
        "object": os.path.join(BASE_DIR, "test/test05/libs/02musl-libc/libc_custom.o")
    },
    {
        "name": "libinitargs.so",
        "path": os.path.join(BASE_DIR, "test/test05/libs/03initargs/"),
        "archive": os.path.join(BASE_DIR, "test/test05/libs/03initargs/libinitargs_pic.a"),
        "object": os.path.join(BASE_DIR, "test/test05/libs/03initargs/libinitargs_custom.o")
    },
    {
        "name": "libcrt.so",
        "path": os.path.join(BASE_DIR, "test/test05/libs/04crt/"),
        "archive": os.path.join(BASE_DIR, "test/test05/libs/04crt/libcrt_pic.a"),
        "object": os.path.join(BASE_DIR, "test/test05/libs/04crt/libcrt_custom.o")
    },
    {
        "name": "libslmin.so",
        "path": os.path.join(BASE_DIR, "test/test05/libs/05slmin/"),
        "archive": os.path.join(BASE_DIR, "test/test05/libs/05slmin/libslmin_pic.a"),
        "object": os.path.join(BASE_DIR, "test/test05/libs/05slmin/libslmin_custom.o")
    },
    {
        "name": "liblwip.so",
        "path": os.path.join(BASE_DIR, "test/test05/libs/06lwip/"),
        "archive": os.path.join(BASE_DIR, "test/test05/libs/06lwip/liblwip_pic.a"),
        "object": os.path.join(BASE_DIR, "test/test05/libs/06lwip/liblwip_custom.o")
    },
    {
        "name": "libsod.so",
        "path": os.path.join(BASE_DIR, "test/test05/libs/07sod/"),
        "archive": os.path.join(BASE_DIR, "test/test05/libs/07sod/libsod_pic.a"),
        "object": os.path.join(BASE_DIR, "test/test05/libs/07sod/libsod_custom.o")
    },
    {
        "name": "libubench.so",
        "path": os.path.join(BASE_DIR, "test/test05/libs/08ubench/"),
        "archive": os.path.join(BASE_DIR, "test/test05/libs/08ubench/libubench_pic.a"),
        "object": os.path.join(BASE_DIR, "test/test05/libs/08ubench/libubench_custom.o")
    },
    {
        "name": "libchan.so",
        "path": os.path.join(BASE_DIR, "test/test05/libs/09chan/"),
        "archive": os.path.join(BASE_DIR, "test/test05/libs/09chan/libchan_pic.a"),
        "object": os.path.join(BASE_DIR, "test/test05/libs/09chan/libchan_custom.o")
    }
]
