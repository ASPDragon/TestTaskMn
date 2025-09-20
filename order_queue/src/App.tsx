import { useEffect, useState } from "react";

interface Item {
  id: number;
  value: string;
}

export default function App() {
  const [items, setItems] = useState<Item[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchItems = () => {
      fetch("http://localhost:8000/items/", {
        credentials: "include", // needed for CSRF cookies
      })
        .then((res) => {
          if (!res.ok) throw new Error("Failed to fetch items");
          return res.json();
        })
        .then((data: Item[]) => {
          setItems(data);
          setLoading(false);
        })
        .catch((err) => {
          setError(err.message);
          setLoading(false);
        });
    };

    fetchItems(); // initial fetch

    const interval = setInterval(fetchItems, 3000); // poll every 3 seconds
    return () => clearInterval(interval); // cleanup on unmount
  }, []);

  if (loading) return <p className="p-4">Loading...</p>;
  if (error) return <p className="p-4 text-red-500">Error: {error}</p>;

  return (
    <div className="p-4">
      <h2 className="text-xl font-bold mb-2">Fetched Items</h2>
      <ul className="list-disc pl-6">
        {items.map((item) => (
          <li key={item.id} className="mb-1">
            {item.value}
          </li>
        ))}
      </ul>
    </div>
  );
}
