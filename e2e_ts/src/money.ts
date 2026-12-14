export function calcTotal(order: number[]): number {
  return Math.round(order.reduce((a, b) => a + b, 0));
}

export const rate = (currency: string): number => 1;

export class Order {
  save(): string {
    return "order";
  }
}

export class User {
  save(): string {
    return "user";
  }
}

export default function fmt(n: number): string {
  return String(n);
}
