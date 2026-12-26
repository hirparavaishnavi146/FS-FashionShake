import productsData from '../../data/products.json';
import type { CartItem, CartLine, Product } from './types';

export const products: Product[] = productsData;

/** Adds name, price and photo to the cart lines saved in the database. */
export function fillCart(lines: CartLine[]): CartItem[] {
  return lines.flatMap((line) => {
    const product = products.find((p) => p.id === line.id);
    return product
      ? [{ ...line, name: product.name, price: product.price, image: product.image }]
      : [];
  });
}
