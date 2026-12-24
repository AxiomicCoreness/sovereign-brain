// SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas (MrTeanotCoffee) <mrteanotcoffee@gmail.com>
// SPDX-License-Identifier: LicenseRef-Clarke-Yoursa-Tee
package BACnetCodec4cj.InterFaces

public interface IFromUInt32<T> {
    static func fromUInt32(arg_tag: UInt32): T
}
