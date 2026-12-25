import { useEffect, useState } from 'react';
import { searchProducts } from './api';

interface Searchable {
  id: number;
  name: string;
  category: string;
}

/** Ids matching the query, or null when there is no search text. */
export function useProductSearch(query: string, products: Searchable[]): number[] | null {
  const [ids, setIds] = useState<number[] | null>(null);

  useEffect(() => {
    if (!query) {
      setIds(null);
      return;
    }
    const controller = new AbortController();
    const timer = setTimeout(() => {
      searchProducts(query, controller.signal)
        .then((found) => !controller.signal.aborted && setIds(found))
        .catch(() => {
          if (controller.signal.aborted) return;
          // Server unreachable: match in the browser so search keeps working
          const text = query.toLowerCase();
          setIds(
            products
              .filter((p) => `${p.name}\n${p.category}`.toLowerCase().includes(text))
              .map((p) => p.id)
          );
        });
    }, 120);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [query, products]);

  return query ? ids : null;
}
