import React from 'react';

const ProductCard = ({ product }) => {
  const { title, price, platform, url, image_url, currency = 'USD' } = product;

  const formatPrice = (p, c) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: c,
    }).format(p);
  };

  const getBadgeClass = (p) => {
    const low = p.toLowerCase();
    if (low.includes('amazon')) return 'badge-amazon';
    if (low.includes('ebay')) return 'badge-ebay';
    if (low.includes('walmart')) return 'badge-walmart';
    return '';
  };

  return (
    <div className="product-card glass animate-fade">
      <div className={`marketplace-badge ${getBadgeClass(platform)}`}>
        {platform}
      </div>
      <img
        src={image_url || '/placeholder.png'}
        alt={title}
        className="product-image"
        onError={(e) => {
          e.target.src = 'https://via.placeholder.com/400x300?text=No+Image';
        }}
      />
      <h3 className="product-title" title={title}>
        {title}
      </h3>
      <div className="product-price">
        {formatPrice(price, currency)}
      </div>
      <a
        href={url}
        target="_blank"
        rel="noopener noreferrer"
        className="buy-btn"
      >
        View Details &rarr;
      </a>
    </div>
  );
};

export default ProductCard;
