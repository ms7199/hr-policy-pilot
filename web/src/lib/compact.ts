type Compact<T> = { [K in keyof T]?: Exclude<T[K], undefined> };

/**
 * Drop keys whose value is undefined, so optional fields are left out of a request
 * instead of being sent empty (and so strict optional types are satisfied).
 */
export function compact<T extends Record<string, unknown>>(value: T): Compact<T> {
  return Object.fromEntries(Object.entries(value).filter(([, v]) => v !== undefined)) as Compact<T>;
}
