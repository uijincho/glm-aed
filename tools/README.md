# Portable GLM 3.3.5 (for Oscar)

`glm-3.3.5-portable.tar.xz` is the official Ubuntu 24.04 build of GLM 3.3.5 (with AED, `wq_lib = 'api'`)
from `binaries/ubuntu/24.04/glm_3.3.5-0_amd64.deb`, packed with every shared library it needs,
including its own glibc loader. That lets it run on Oscar (RHEL 9, glibc 2.34) even though the
Ubuntu build needs glibc 2.38 and libnetcdf.so.19 / libgd.so.3.

It was tested in an empty chroot (no system libraries at all): Sparkling, Woods, FCR and
Lake Alexandrina (with AED) all run to "Model Run Complete".

```bash
mkdir -p ~/opt && tar xJf tools/glm-3.3.5-portable.tar.xz -C ~/opt
~/opt/glmbundle/glm --help          # wrapper script: runs glm.bin through lib/ld-linux-x86-64.so.2
```

The `--xdisp` plotting window won't work on Oscar (no X display); it isn't needed.
