function priceOf(cart, sku) {
  const item = cart.items.find((entry) => entry.sku === sku);
  return item.price * item.quantity;
}

module.exports = { priceOf };
