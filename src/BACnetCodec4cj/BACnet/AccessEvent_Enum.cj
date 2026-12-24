// SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas (MrTeanotCoffee) <mrteanotcoffee@gmail.com>
// SPDX-License-Identifier: LicenseRef-Clarke-Yoursa-Tee
package BACnetCodec4cj.BACnet

import BACnetCodec4cj.InterFaces.*
import BACnetCodec4cj.BACnetCodecException.DecodeException
import BACnetCodec4cj.BACnetCodecException.EncodeException

public enum AccessEvent <: IToUInt32 {
    none | forcedstart | start | stop | notready | ready |
    emergency_power_off | normal_power_on | emergency_stop |
    abnormal_stop | ready_not_running | running | fault | fault_reset

    public func toUInt32(): UInt32 {
        match this {
            case none => 0
            case forcedstart => 1
            case start => 2
            case stop => 3
            case notready => 4
            case ready => 5
            case emergency_power_off => 6
            case normal_power_on => 7
            case emergency_stop => 8
            case abnormal_stop => 9
            case ready_not_running => 10
            case running => 11
            case fault => 12
            case fault_reset => 13
        }
    }

    public static func fromUInt32(arg_tag: UInt32): AccessEvent {
        match arg_tag {
            case 0 => none
            case 1 => forcedstart
            case 2 => start
            case 3 => stop
            case 4 => notready
            case 5 => ready
            case 6 => emergency_power_off
            case 7 => normal_power_on
            case 8 => emergency_stop
            case 9 => abnormal_stop
            case 10 => ready_not_running
            case 11 => running
            case 12 => fault
            case 13 => fault_reset
            case _ => throw DecodeException("unknown AccessEvent tag: ${arg_tag}")
        }
    }

    public static func fromString(arg_str: String): AccessEvent {
        let normalized = compatNormalize(arg_str)
        match normalized {
            case "none" => none
            case "forcedstart" => forcedstart
            case "start" => start
            case "stop" => stop
            case "notready" => notready
            case "ready" => ready
            case "emergency_power_off" => emergency_power_off
            case "normal_power_on" => normal_power_on
            case "emergency_stop" => emergency_stop
            case "abnormal_stop" => abnormal_stop
            case "ready_not_running" => ready_not_running
            case "running" => running
            case "fault" => fault
            case "fault_reset" => fault_reset
            case _ => throw DecodeException("unknown AccessEvent name: ${arg_str}")
        }
    }

    public func toString(): String {
        match this {
            case none => "none"
            case forcedstart => "forcedstart"
            case start => "start"
            case stop => "stop"
            case notready => "notready"
            case ready => "ready"
            case emergency_power_off => "emergency_power_off"
            case normal_power_on => "normal_power_on"
            case emergency_stop => "emergency_stop"
            case abnormal_stop => "abnormal_stop"
            case ready_not_running => "ready_not_running"
            case running => "running"
            case fault => "fault"
            case fault_reset => "fault_reset"
        }
    }
}
