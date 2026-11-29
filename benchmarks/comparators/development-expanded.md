# SigMap Query Context
Generated: 2026-11-29T12:34:27.257Z

## src/middleware/persist.ts
```
export interface StateStorage  :7-11
export interface PersistStorage  :18-24
export interface PersistOptions  :63-121
export type StorageValue  :13-13
export function createJSONStorage(getStorage, options?,) → PersistStorage<S, unknown> | u  :31-61
```

## src/middleware/combine.ts
```
export function combine(initialState, create,) → StateCreator<Write<T, U>, Mps,  :5-15
```

## src/react.ts
```
export type UseBoundStore  :39-39
export function useStore(api, selector,) → U export function useStore<TSt  :21-37
export function useStore(api, selector = identity as any,)  :26-37
```

## src/vanilla.ts
```
export interface StoreApi  :9-14
export interface StoreMutators  :40-40
export type ExtractState  :16-16
export type Mutate  :20-20
export type StoreMutatorIdentifier  :41-41
```

## src/traditional.ts
```
export type UseBoundStoreWithEqualityFn  :47-47
export function useStoreWithEqualityFn(api, selector = identity as any, equalityFn?,)  :31-45
```

## Source (top symbols)

### src/middleware/persist.ts:7-11  — export interface StateStorage
```
export interface StateStorage<R = unknown> {
  getItem: (name: string) => string | null | Promise<string | null>
  setItem: (name: string, value: string) => R
  removeItem: (name: string) => R
}
```

### src/middleware/persist.ts:18-24  — export interface PersistStorage
```
export interface PersistStorage<S, R = unknown> {
  getItem: (
    name: string,
  ) => StorageValue<S> | null | Promise<StorageValue<S> | null>
  setItem: (name: string, value: StorageValue<S>) => R
  removeItem: (name: string) => R
}
```

### src/middleware/persist.ts:63-121  — export interface PersistOptions
```
export interface PersistOptions<
  S,
  PersistedState = S,
  PersistReturn = unknown,
> {
  /** Name of the storage (must be unique) */
  name: string
  /**
   * Use a custom persist storage.
   *
   * Combining `createJSONStorage` helps creating a persist storage
   * with JSON.parse and JSON.stringify.
   *
   * @default createJSONStorage(() => localStorage)
   */
  storage?: PersistStorage<PersistedState, PersistReturn> | undefined
  /**
   * Filter the persisted value.
   *
   * @params state The state's value
   */
  partialize?: (state: S) => PersistedState
  /**
   * A function returning another (optional) function.
   * The main function will be called before the state rehydration.
   * The returned function will be called after the state rehydration or when an error occurred.
   */
  onRehydrateStorage?: (
    state: S,
  ) => ((state?: S, error?: unknown) => void) | void
  /**
   * If the stored state's version mismatch the one specified here, the storage will not be used.
   * This is useful when adding a breaking change to your store.
   */
  version?: number
  /**
   * A function to perform persisted state migration.
   * This function will be called when persisted state versions mismatch with the one specified here.
   */
  migrate?: (
    persistedState: unknown,
    version: number,
  ) => PersistedState | Promise<PersistedState>
  /**
   * A function to perform custom hydration merges when combining the stored state with the current one.
   * By default, this function does a shallow merge.
   */
  merge?: (persistedState: unknown, currentState: S) => S

  /**
   * An optional boolean that will prevent the persist middleware from triggering hydration on initialization,
   * This allows you to call `rehydrate()` at a specific point in your apps rendering life-cycle.
   *
   * This is useful in SSR application.
   *
   * @default false
   */
  skipHydration?: boolean
}
```

### src/middleware/combine.ts:5-15  — export function combine(initialState, create,) → StateCreator<Write<T, U>, Mps,
```
export function combine<
  T extends object,
  U extends object,
  Mps extends [StoreMutatorIdentifier, unknown][] = [],
  Mcs extends [StoreMutatorIdentifier, unknown][] = [],
>(
  initialState: T,
  create: StateCreator<T, Mps, Mcs, U>,
): StateCreator<Write<T, U>, Mps, Mcs> {
  return (...args) => Object.assign({}, initialState, (create as any)(...args))
}
```

### src/react.ts:39-39  — export type UseBoundStore
```
export type UseBoundStore<S extends ReadonlyStoreApi<unknown>> = {
```

### src/react.ts:21-37  — export function useStore(api, selector,) → U export function useStore<TSt
```
export function useStore<S extends ReadonlyStoreApi<unknown>, U>(
  api: S,
  selector: (state: ExtractState<S>) => U,
): U

export function useStore<TState, StateSlice>(
  api: ReadonlyStoreApi<TState>,
  selector: (state: TState) => StateSlice = identity as any,
) {
  const slice = React.useSyncExternalStore(
    api.subscribe,
    React.useCallback(() => selector(api.getState()), [api, selector]),
    React.useCallback(() => selector(api.getInitialState()), [api, selector]),
  )
  React.useDebugValue(slice)
  return slice
}
```

### src/react.ts:26-37  — export function useStore(api, selector = identity as any,)
```
export function useStore<TState, StateSlice>(
  api: ReadonlyStoreApi<TState>,
  selector: (state: TState) => StateSlice = identity as any,
) {
  const slice = React.useSyncExternalStore(
    api.subscribe,
    React.useCallback(() => selector(api.getState()), [api, selector]),
    React.useCallback(() => selector(api.getInitialState()), [api, selector]),
  )
  React.useDebugValue(slice)
  return slice
}
```

### src/vanilla.ts:9-14  — export interface StoreApi
```
export interface StoreApi<T> {
  setState: SetStateInternal<T>
  getState: () => T
  getInitialState: () => T
  subscribe: (listener: (state: T, prevState: T) => void) => () => void
}
```

### src/vanilla.ts:40-40  — export interface StoreMutators
```
export interface StoreMutators<S, A> {}
```

### src/vanilla.ts:16-16  — export type ExtractState
```
export type ExtractState<S> = S extends { getState: () => infer T } ? T : never
```

### src/traditional.ts:47-47  — export type UseBoundStoreWithEqualityFn
```
export type UseBoundStoreWithEqualityFn<S extends ReadonlyStoreApi<unknown>> = {
```

### src/traditional.ts:31-45  — export function useStoreWithEqualityFn(api, selector = identity as any, equalityFn?,)
```
export function useStoreWithEqualityFn<TState, StateSlice>(
  api: ReadonlyStoreApi<TState>,
  selector: (state: TState) => StateSlice = identity as any,
  equalityFn?: (a: StateSlice, b: StateSlice) => boolean,
) {
  const slice = useSyncExternalStoreWithSelector(
    api.subscribe,
    api.getState,
    api.getInitialState,
    selector,
    equalityFn,
  )
  React.useDebugValue(slice)
  return slice
}
```

## Blast radius
```
src/middleware/persist.ts  ← 0 direct, 0 total dependent file(s)
src/middleware/combine.ts  ← 1 direct, 6 total dependent file(s)
src/react.ts  ← 1 direct, 9 total dependent file(s)
src/vanilla.ts  ← 11 direct, 19 total dependent file(s)
src/traditional.ts  ← 2 direct, 2 total dependent file(s)
```
