'use client';

import React, { useState, useEffect } from 'react';
import ProductCard from '../components/ProductCard';
import { Search, Filter, Loader2, Sparkles } from 'lucide-react';

export default function Home() {
  const [query, setQuery] = useState('');
  const [minPrice, setMinPrice] = useState('');
  const [maxPrice, setMaxPrice] = useState('');
  const [condition, setCondition] = useState('any');
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [suggestion, setSuggestion] = useState('');

  const handleSearch = async (e) => {
    if (e) e.preventDefault();
    if (!query) return;

    setLoading(true);
    setSuggestion('');
    try {
      const response = await fetch('http://localhost:8000/api/search', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          query,
          min_price: minPrice ? parseFloat(minPrice) : null,
          max_price: maxPrice ? parseFloat(maxPrice) : null,
          item_condition: condition,
          result_mode: 'top_5_overall'
        }),
      });

      if (!response.ok) throw new Error('Backend failed to respond');
      const data = await response.json();

      if (data.type === 'products') {
        setResults(data.data || []);
      } else {
        setResults([]);
      }
      setSuggestion(data.suggestion || '');
    } catch (err) {
      console.error(err);
      alert('Search failed. Is the FastAPI backend running?');
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="container animate-fade">
      <div className="search-container">
        <h1 className="font-title text-4xl mb-4 text-center text-white">
          <Sparkles className="inline-block mr-2 text-primary" />
          MCP Shopping Engine
        </h1>
        <p className="text-text-muted mb-8 text-center">
          Compare prices across Amazon, eBay, and Walmart instantly.
        </p>

        <form onSubmit={handleSearch} className="search-bar-wrap mb-4">
          <input
            type="text"
            className="search-input"
            placeholder="Search for something... (e.g. iPhone 15 Pro)"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <button
            type="submit"
            className="absolute right-4 top-1/2 -translate-y-1/2 p-2 text-primary hover:text-white transition-colors"
          >
            <Search size={24} />
          </button>
        </form>

        <div className="filters-row">
          <div className="flex gap-2">
            <select
              className="filter-select"
              value={condition}
              onChange={(e) => setCondition(e.target.value)}
            >
              <option value="any">Any Condition</option>
              <option value="new">Brand New</option>
              <option value="refurbished">Refurbished</option>
            </select>
          </div>
          <div className="flex gap-2 items-center">
            <Filter size={18} className="text-text-muted" />
            <input
              type="number"
              placeholder="Min $"
              className="filter-input w-24"
              value={minPrice}
              onChange={(e) => setMinPrice(e.target.value)}
            />
            <input
              type="number"
              placeholder="Max $"
              className="filter-input w-24"
              value={maxPrice}
              onChange={(e) => setMaxPrice(e.target.value)}
            />
          </div>
        </div>
      </div>

      {suggestion && (
        <div className="glass p-6 mb-8 rounded-2xl italic flex items-start gap-4">
          <div className="text-primary font-bold">💡 Tip:</div>
          <p className="text-text-muted">{suggestion}</p>
        </div>
      )}

      {loading ? (
        <div className="flex flex-col items-center justify-center p-20 gap-4">
          <Loader2 className="animate-spin text-primary" size={48} />
          <p className="text-text-muted font-bold tracking-widest uppercase text-xs">
            Scanning Marketplace Data...
          </p>
        </div>
      ) : (
        <div className="grid-products">
          {results.map((product, i) => (
            <ProductCard key={i} product={product} />
          ))}
        </div>
      )}

      {!loading && results.length === 0 && query && (
        <div className="text-center p-20 text-text-muted italic">
          No products found matching those criteria.
        </div>
      )}
    </main>
  );
}
