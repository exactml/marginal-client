export function calcTotal(order) {
  return order.reduce((a, b) => a + b, 0);
}
