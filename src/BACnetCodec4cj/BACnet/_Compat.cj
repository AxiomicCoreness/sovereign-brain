// SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas (MrTeanotCoffee) <mrteanotcoffee@gmail.com>
// SPDX-License-Identifier: LicenseRef-Clarke-Yoursa-Tee
package BACnetCodec4cj.BACnet

import std.convert.*

func compatNormalize(s: String): String {
    s.toAsciiLower().replace("-", "_").trimAscii()
}

func compatTryUInt32(s: String): Option<UInt32> {
    // cjc 0.53.x: UInt32.tryParse(s)
    // cjc older:   try { Some(UInt32.parse(s)) } catch (_: Exception) { None }
    UInt32.tryParse(s)
}
