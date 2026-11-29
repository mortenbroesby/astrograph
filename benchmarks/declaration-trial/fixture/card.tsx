import { selectPear as chooseFruit } from "./picker";
export function FruitCard() {
  return <button onClick={() => chooseFruit("pear")}>Vælg 🍐</button>;
}
