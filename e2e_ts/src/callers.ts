import fmt, { calcTotal, calcTotal as ct, rate, Order, User } from "./money";
import { calcTotal as viaBarrel } from "./index";

export function plain() {
  return calcTotal([1]); // E:T1
}

export function aliased() {
  return ct([2]); // E:T2
}

export function orderSave() {
  return new Order().save(); // E:T3a
}

export function userSave() {
  return new User().save(); // E:T3b
}

export function arrow() {
  return rate("USD"); // E:T4
}

export function defaultExport() {
  return fmt(1); // E:T5
}

export function barrel() {
  return viaBarrel([3]); // E:T7
}
