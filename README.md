# Linux Kernel Vulnerability Filtering PoC

## Installing


Please use Python venv
```
python -m venv .venv
source .venv/bin/activate
```

Use the following command to install:
```
pip install .
```

## Usage
### Parse Kbuild/Makefile

```
kernelconf-parser kbuild [options] PATH

Parse Kbuild/Makefile of linux kernel given PATH
```

Example:

```
kernelconf-parser kbuild /git/gregkh/linux > kbuild.json
```

As a result, a kbuild.json file is generated.

### Generate OpenVEX JSON

```
usage: kernelconf-parser generate-vex \
  --db-path <path> \
  --kbuild <kbuild json path> \
  --dotconfig <dotconfig path> \
  --version <linux version>
```

Example:

```
usage: kernelconf-parser generate-vex \
  --db-path /git/vulns \
  --kbuild ./kbuild.json \
  --dotconfig /git/linux/build/.config \
  --version 7.2.13
```

As a result, a kbuild.json file is generated.

### Parse .config (Optional)

```
Usage: kernelconf-parser dotconfig PATH

Dump .config of PATH
```

Example:

```
kernelconf-parser dotconfig /data/github/gregkh/build/.config > defconfig.json
```

The result is written to defconfig.json.
