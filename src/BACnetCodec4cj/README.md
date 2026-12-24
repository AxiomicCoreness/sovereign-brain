<!--
SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
SPDX-License-Identifier: MIT
timestamp-iso8601: 2026-12-22T00:00:00Z
-->

# BACnetCodec4cj — BACnet AccessEvent Enum Codec (Cangjie)

![License: LicenseRef-Clarke-Yoursa-Tee](https://img.shields.io/badge/License-LicenseRef--Clarke--Yoursa--Tee-blue.svg)
![Cangjie: 0.53.0](https://img.shields.io/badge/Cangjie-0.53.0-orange.svg)
![Version: 1.0.0](https://img.shields.io/badge/Version-1.0.0-green.svg)

BACnet codec for the AccessEvent enumeration, implemented in Cangjie (仓颉). Provides encode/decode interfaces for BACnet protocol data units with type-safe UInt32 and String conversions.

## Module Structure

```text
src/BACnetCodec4cj/
├── BACnet/
│   └── _Compat.cj              ← compiler compatibility layer
├── BACnetCodecException/
│   ├── DecodeException.cj      ← decode failure exception
│   └── EncodeException.cj      ← encode failure exception
├── InterFaces/
│   ├── IFromUInt32.cj          ← UInt32 → T conversion interface
│   ├── IToUInt32.cj            ← T → UInt32 conversion interface
│   └── IFromString.cj          ← String → T conversion interface
```

### BACnet/_Compat.cj

Compiler compatibility shim for `cjc` 0.53.x. Provides:

- `compatNormalize(s: String): String` — lowercase, replace `-` with `_`, trim
- `compatTryUInt32(s: String): Option<UInt32>` — safe parse via `UInt32.tryParse`

### InterFaces

Three generic conversion interfaces for BACnet enum codec:

| Interface | Signature | Direction |
|---|---|---|
| `IFromUInt32<T>` | `static func fromUInt32(arg_tag: UInt32): T` | UInt32 → enum |
| `IToUInt32` | `func toUInt32(): UInt32` | enum → UInt32 |
| `IFromString<T>` | `static func fromString(arg_str: String): T` | String → enum |

### BACnetCodecException

Open exception classes subclassing `Exception`:

- `DecodeException(message: String)` — raised when decoding fails
- `EncodeException(message: String)` — raised when encoding fails

## Build

```bash
# Requires Cangjie compiler (cjc) 0.53.0+
cjpm build
```

`cjpm.toml` configuration:

```toml
[package]
  cjc-version = "0.53.0"
  name = "BACnetCodec4cj"
  description = "BACnet AccessEvent enum codec (Cangjie)"
  version = "1.0.0"
  output-type = "static"
  src-dir = "src"
  target-dir = "target"
```

## License

All `.cj` files use a 2-line SPDX header with `LicenseRef-Clarke-Yoursa-Tee` (NOT MIT):

```
// SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas (MrTeanotCoffee) <mrteanotcoffee@gmail.com>
// SPDX-License-Identifier: LicenseRef-Clarke-Yoursa-Tee
```

License text: [`LICENSES/LicenseRef-Clarke-Yoursa-Tee.txt`](../../LICENSES/LicenseRef-Clarke-Yoursa-Tee.txt)

DEP5 copyright format: [`.reuse/dep5`](../../.reuse/dep5)

## CI Audit

The BACnet codec audit runs via `.github/workflows/ledger-unison.yml` (rewired from ledger-unison to BACnet exception discovery). 8 static checks:

1. File structure (6 .cj + cjpm.toml + LICENSES + DEP5)
2. SPDX header validation (2-line LicenseRef format)
3. Package name consistency (`BACnetCodec4cj.<subdir>`)
4. Interface completeness (3 interfaces, correct signatures)
5. Exception class audit (DecodeException + EncodeException)
6. cjpm.toml validation (name, cjc-version, output-type)
7. Pattern discovery (tryParse, toAsciiLower, Exception anomalies)
8. License + DEP5 consistency

No external dependencies required — Python stdlib only (`tomllib`, `re`, `pathlib`).
