import { useState, useEffect } from 'react';
import { ImageWithFallback } from './figma/ImageWithFallback';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Badge } from './ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './ui/tabs';
import {
  Heart,
  Search,
  User,
  Menu,
  Filter,
  Star,
  ShoppingCart,
  Leaf,
  Camera,
  Users,
  Gift,
  TrendingUp,
  Recycle,
  Sparkles,
} from 'lucide-react';
import { Chatbot } from './Chatbot';
import { ARTryOn } from './ARTryOn';
import { TreasureHunt } from './TreasureHunt';
import { FriendReview } from './FriendReview';
import { VoiceShopping } from './VoiceShopping';
import { CartDrawer } from './CartDrawer';
import { SizeFinder } from './SizeFinder';
import { BuyBackProgram } from './BuyBackProgram';
import { ProductDetail } from './ProductDetail';
import { FashionShakeLogo } from './FashionShakeLogo';
import { toast } from 'sonner';
import productsData from '../../../data/products.json';
import { useProductSearch } from '../../lib/useProductSearch';

interface Product {
  id: number;
  name: string;
  price: number;
  originalPrice?: number;
  image: string;
  category: string;
  rating: number;
  isNew?: boolean;
  discount?: string;
  isEco?: boolean;
  isTreasure?: boolean;
  treasureCode?: string;
  treasureDiscount?: string;
}

interface CartItem {
  id: number;
  name: string;
  price: number;
  image: string;
  quantity: number;
  size?: string;
}

const products: Product[] = productsData;

const categories = ['All', 'Men', 'Women', 'Shoes', 'Formal', 'Casual'];

export function ShoppingPage() {
  const [selectedCategory, setSelectedCategory] = useState('All');
  const [searchQuery, setSearchQuery] = useState('');
  const [favorites, setFavorites] = useState<number[]>([]);
  const [cart, setCart] = useState<CartItem[]>([]);
  const [selectedProduct, setSelectedProduct] = useState<Product | null>(null);
  const [showARTryOn, setShowARTryOn] = useState(false);
  const [showTreasureHunt, setShowTreasureHunt] = useState(false);
  const [showFriendReview, setShowFriendReview] = useState(false);
  const [showCart, setShowCart] = useState(false);
  const [showSizeFinder, setShowSizeFinder] = useState(false);
  const [showBuyBack, setShowBuyBack] = useState(false);
  const [showProductDetail, setShowProductDetail] = useState(false);
  const [treasureFound, setTreasureFound] = useState<{
    code: string;
    discount: string;
  } | null>(null);
  const [currentTab, setCurrentTab] = useState('shop');
  const [buybackCredits, setBuybackCredits] = useState(0);

  // Load buyback credits from localStorage on mount
  useEffect(() => {
    const savedCredits = parseFloat(localStorage.getItem('buybackCredits') || '0');
    setBuybackCredits(savedCredits);
  }, []);

  const handleCreditsAdded = (credits: number) => {
    setBuybackCredits((prev) => prev + credits);
    toast.success(`₹${credits} buyback credits added to your account!`, {
      description: 'Use them on your next purchase',
    });
  };

  const handleBuybackCreditsUsed = (creditsUsed: number) => {
    const newCredits = Math.max(0, buybackCredits - creditsUsed);
    setBuybackCredits(newCredits);
    localStorage.setItem('buybackCredits', newCredits.toString());
  };

  const toggleFavorite = (id: number) => {
    setFavorites((prev) => {
      const newFavorites = prev.includes(id)
        ? prev.filter((fav) => fav !== id)
        : [...prev, id];
      
      toast.success(
        prev.includes(id) ? 'Removed from favorites' : 'Added to favorites!'
      );
      return newFavorites;
    });
  };

  const addToCart = (product: Product, size: string = 'M') => {
    const existingItem = cart.find((item) => item.id === product.id && item.size === size);
    
    if (existingItem) {
      setCart((prev) =>
        prev.map((item) =>
          item.id === product.id && item.size === size
            ? { ...item, quantity: item.quantity + 1 }
            : item
        )
      );
    } else {
      setCart((prev) => [
        ...prev,
        {
          id: product.id,
          name: product.name,
          price: product.price,
          image: product.image,
          quantity: 1,
          size,
        },
      ]);
    }
    
    toast.success(`${product.name} (Size ${size}) added to cart!`);
  };

  const updateCartQuantity = (id: number, quantity: number) => {
    setCart((prev) =>
      prev.map((item) => (item.id === id ? { ...item, quantity } : item))
    );
  };

  const removeFromCart = (id: number) => {
    setCart((prev) => prev.filter((item) => item.id !== id));
    toast.success('Item removed from cart');
  };

  const handleCheckout = () => {
    toast.success('Proceeding to checkout...');
    setShowCart(false);
  };

  const handleProductClick = (product: Product) => {
    setSelectedProduct(product);
    if (product.isTreasure && product.treasureCode && product.treasureDiscount) {
      setTreasureFound({
        code: product.treasureCode,
        discount: product.treasureDiscount,
      });
      setShowTreasureHunt(true);
    } else {
      setShowProductDetail(true);
    }
  };

  const handleVoiceSearch = (query: string) => {
    setSearchQuery(query);
    toast.success(`Searching for: ${query}`);
  };

  // Text search runs in Python (api/search.py)
  const matchingIds = useProductSearch(searchQuery, products);

  const filteredProducts = products.filter((product) => {
    const matchesCategory =
      selectedCategory === 'All' || product.category === selectedCategory;
    const matchesSearch = matchingIds === null || matchingIds.includes(product.id);
    
    let matchesTab = true;
    if (currentTab === 'sustainable') {
      matchesTab = product.isEco === true;
    } else if (currentTab === 'trending') {
      matchesTab = product.isNew === true || product.rating >= 4.7;
    }
    
    return matchesCategory && matchesSearch && matchesTab;
  });

  const ecoProducts = products.filter((p) => p.isEco);

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-3">
              <Button variant="ghost" size="icon">
                <Menu className="w-6 h-6" />
              </Button>
              <div className="flex items-center gap-2">
                <FashionShakeLogo className="w-8 h-8" />
                <h1 className="text-xl tracking-wide bg-gradient-to-r from-purple-600 to-pink-600 bg-clip-text text-transparent">
                  FASHION SHAKE
                </h1>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <VoiceShopping onSearch={handleVoiceSearch} />
              <Button variant="ghost" size="icon">
                <User className="w-5 h-5" />
              </Button>
              <Button
                variant="ghost"
                size="icon"
                className="relative"
                onClick={() => setShowCart(true)}
              >
                <ShoppingCart className="w-5 h-5" />
                {cart.length > 0 && (
                  <span className="absolute -top-1 -right-1 bg-gradient-to-r from-purple-600 to-pink-600 text-white text-xs rounded-full w-5 h-5 flex items-center justify-center">
                    {cart.reduce((sum, item) => sum + item.quantity, 0)}
                  </span>
                )}
              </Button>
            </div>
          </div>

          {/* Search Bar */}
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
            <Input
              type="text"
              placeholder="Search for products or try voice search..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-10 pr-4"
            />
          </div>
        </div>
      </header>

      {/* Feature Banner */}
      <div className="bg-gradient-to-r from-purple-600 via-pink-600 to-orange-600 text-white py-3">
        <div className="max-w-7xl mx-auto px-4">
          <div className="flex items-center justify-center gap-6 text-sm overflow-x-auto">
            <button
              onClick={() => selectedProduct && setShowARTryOn(true)}
              className="flex items-center gap-2 shrink-0 hover:opacity-80 transition-opacity"
            >
              <Camera className="w-4 h-4" />
              <span>AR Try-On</span>
            </button>
            <button className="flex items-center gap-2 shrink-0 hover:opacity-80 transition-opacity">
              <Gift className="w-4 h-4" />
              <span>Treasure Hunt</span>
            </button>
            <button
              onClick={() => selectedProduct && setShowFriendReview(true)}
              className="flex items-center gap-2 shrink-0 hover:opacity-80 transition-opacity"
            >
              <Users className="w-4 h-4" />
              <span>Friend Reviews</span>
            </button>
            <button
              onClick={() => setShowBuyBack(true)}
              className="flex items-center gap-2 shrink-0 hover:opacity-80 transition-opacity"
            >
              <Leaf className="w-4 h-4" />
              <span>Eco-Friendly</span>
            </button>
          </div>
        </div>
      </div>

      {/* Tabs Navigation */}
      <div className="bg-white border-b sticky top-[120px] z-30">
        <div className="max-w-7xl mx-auto px-4">
          <Tabs value={currentTab} onValueChange={setCurrentTab} className="w-full">
            <TabsList className="w-full justify-start border-b-0 bg-transparent h-auto p-0">
              <TabsTrigger
                value="shop"
                className="data-[state=active]:border-b-2 data-[state=active]:border-purple-600 rounded-none"
              >
                Shop All
              </TabsTrigger>
              <TabsTrigger
                value="sustainable"
                className="data-[state=active]:border-b-2 data-[state=active]:border-purple-600 rounded-none"
              >
                <Leaf className="w-4 h-4 mr-2" />
                Sustainable
              </TabsTrigger>
              <TabsTrigger
                value="trending"
                className="data-[state=active]:border-b-2 data-[state=active]:border-purple-600 rounded-none"
              >
                <TrendingUp className="w-4 h-4 mr-2" />
                Trending
              </TabsTrigger>
            </TabsList>
          </Tabs>
        </div>
      </div>

      {/* Categories */}
      <div className="bg-white border-b sticky top-[168px] z-20">
        <div className="max-w-7xl mx-auto px-4">
          <div className="flex items-center gap-2 py-3 overflow-x-auto">
            <Button variant="ghost" size="icon" className="shrink-0">
              <Filter className="w-5 h-5" />
            </Button>
            {categories.map((category) => (
              <Button
                key={category}
                variant={selectedCategory === category ? 'default' : 'outline'}
                onClick={() => setSelectedCategory(category)}
                className={
                  selectedCategory === category
                    ? 'shrink-0 bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700'
                    : 'shrink-0'
                }
              >
                {category}
              </Button>
            ))}
          </div>
        </div>
      </div>

      {/* Products Grid */}
      <div className="max-w-7xl mx-auto px-4 py-6">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-lg">
            {filteredProducts.length} Products
          </h2>
          {currentTab === 'sustainable' && (
            <Badge className="bg-green-600">
              <Leaf className="w-3 h-3 mr-1" />
              Eco-Friendly Collection
            </Badge>
          )}
        </div>

        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
          {filteredProducts.map((product) => (
            <div
              key={product.id}
              className="bg-white rounded-lg overflow-hidden shadow-sm hover:shadow-md transition-shadow cursor-pointer"
              onClick={() => handleProductClick(product)}
            >
              <div className="relative aspect-[3/4] bg-gray-100">
                <ImageWithFallback
                  src={product.image}
                  alt={product.name}
                  className="w-full h-full object-cover"
                />
                <div className="absolute top-2 left-2 flex flex-col gap-1">
                  {product.isNew && (
                    <Badge className="bg-green-600">NEW</Badge>
                  )}
                  {product.discount && (
                    <Badge className="bg-red-600">{product.discount}</Badge>
                  )}
                  {product.isEco && (
                    <Badge className="bg-green-700">
                      <Leaf className="w-3 h-3 mr-1" />
                      ECO
                    </Badge>
                  )}
                  {product.isTreasure && (
                    <Badge className="bg-gradient-to-r from-yellow-500 to-orange-500 animate-pulse">
                      <Gift className="w-3 h-3 mr-1" />
                      TREASURE
                    </Badge>
                  )}
                </div>
                <Button
                  variant="ghost"
                  size="icon"
                  className="absolute top-2 right-2 bg-white/80 hover:bg-white"
                  onClick={(e) => {
                    e.stopPropagation();
                    toggleFavorite(product.id);
                  }}
                >
                  <Heart
                    className={`w-5 h-5 ${
                      favorites.includes(product.id)
                        ? 'fill-red-500 text-red-500'
                        : ''
                    }`}
                  />
                </Button>
              </div>

              <div className="p-3">
                <p className="text-xs text-gray-500 mb-1">{product.category}</p>
                <h3 className="text-sm mb-2 line-clamp-1">{product.name}</h3>

                <div className="flex items-center gap-1 mb-2">
                  <Star className="w-4 h-4 fill-yellow-400 text-yellow-400" />
                  <span className="text-xs text-gray-600">{product.rating}</span>
                </div>

                <div className="flex items-center gap-2 mb-3">
                  <span className="text-lg">₹{product.price}</span>
                  {product.originalPrice && (
                    <span className="text-sm text-gray-400 line-through">
                      ₹{product.originalPrice}
                    </span>
                  )}
                </div>

                <div className="flex gap-2">
                  <Button
                    onClick={(e) => {
                      e.stopPropagation();
                      setSelectedProduct(product);
                      setShowARTryOn(true);
                    }}
                    variant="outline"
                    size="sm"
                    className="flex-1"
                  >
                    <Camera className="w-3 h-3 mr-1" />
                    Try
                  </Button>
                  <Button
                    onClick={(e) => {
                      e.stopPropagation();
                      setSelectedProduct(product);
                      setShowFriendReview(true);
                    }}
                    variant="outline"
                    size="sm"
                    className="flex-1"
                  >
                    <Users className="w-3 h-3 mr-1" />
                    Ask
                  </Button>
                </div>

                <Button
                  onClick={(e) => {
                    e.stopPropagation();
                    addToCart(product);
                  }}
                  className="w-full bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700 mt-2"
                  size="sm"
                >
                  Add to Cart
                </Button>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Sustainability Section */}
      <div className="bg-gradient-to-br from-green-50 to-emerald-50 py-12">
        <div className="max-w-7xl mx-auto px-4">
          <div className="text-center mb-8">
            <Recycle className="w-12 h-12 mx-auto mb-3 text-green-700" />
            <h2 className="text-3xl mb-2">Shop Sustainably</h2>
            <p className="text-gray-600">
              Fashion that cares for the planet
            </p>
          </div>
          <div className="grid md:grid-cols-3 gap-6">
            <button
              onClick={() => setShowBuyBack(true)}
              className="bg-white rounded-lg p-6 text-center hover:shadow-lg transition-shadow"
            >
              <div className="w-12 h-12 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-3">
                <Recycle className="w-6 h-6 text-green-700" />
              </div>
              <h3 className="text-lg mb-2">Buy-Back Program</h3>
              <p className="text-sm text-gray-600 mb-3">
                Sell your old clothes back to us and get store credit
              </p>
              <span className="text-sm text-purple-600">Click to Start →</span>
            </button>
            <div className="bg-white rounded-lg p-6 text-center">
              <div className="w-12 h-12 bg-blue-100 rounded-full flex items-center justify-center mx-auto mb-3">
                <Leaf className="w-6 h-6 text-blue-700" />
              </div>
              <h3 className="text-lg mb-2">Eco-Friendly Brands</h3>
              <p className="text-sm text-gray-600">
                Partner with brands that prioritize sustainable materials
              </p>
            </div>
            <div className="bg-white rounded-lg p-6 text-center">
              <div className="w-12 h-12 bg-purple-100 rounded-full flex items-center justify-center mx-auto mb-3">
                <Sparkles className="w-6 h-6 text-purple-700" />
              </div>
              <h3 className="text-lg mb-2">Recycling & Upcycling</h3>
              <p className="text-sm text-gray-600">
                Tools to recycle or upcycle your old clothing items
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Chatbot */}
      <Chatbot />

      {/* Cart Drawer */}
      <CartDrawer
        isOpen={showCart}
        onClose={() => setShowCart(false)}
        items={cart}
        onUpdateQuantity={updateCartQuantity}
        onRemoveItem={removeFromCart}
        onCheckout={handleCheckout}
        buybackCredits={buybackCredits}
        onBuybackCreditsUsed={handleBuybackCreditsUsed}
      />

      {/* Product Detail */}
      {selectedProduct && (
        <ProductDetail
          isOpen={showProductDetail}
          onClose={() => setShowProductDetail(false)}
          product={selectedProduct}
          onAddToCart={(size) => {
            addToCart(selectedProduct, size);
            setShowProductDetail(false);
          }}
          onTryAR={() => {
            setShowProductDetail(false);
            setShowARTryOn(true);
          }}
          onFriendReview={() => {
            setShowProductDetail(false);
            setShowFriendReview(true);
          }}
          onSizeFinder={() => {
            setShowProductDetail(false);
            setShowSizeFinder(true);
          }}
          isFavorite={favorites.includes(selectedProduct.id)}
          onToggleFavorite={() => toggleFavorite(selectedProduct.id)}
        />
      )}

      {/* AR Try-On Modal */}
      {selectedProduct && (
        <ARTryOn
          isOpen={showARTryOn}
          onClose={() => setShowARTryOn(false)}
          productImage={selectedProduct.image}
          productName={selectedProduct.name}
        />
      )}

      {/* Size Finder */}
      {selectedProduct && (
        <SizeFinder
          isOpen={showSizeFinder}
          onClose={() => setShowSizeFinder(false)}
          productName={selectedProduct.name}
          onSizeSelected={(size) => {
            addToCart(selectedProduct, size);
            setShowSizeFinder(false);
          }}
        />
      )}

      {/* Treasure Hunt Modal */}
      {treasureFound && (
        <TreasureHunt
          isOpen={showTreasureHunt}
          onClose={() => {
            setShowTreasureHunt(false);
            setTreasureFound(null);
          }}
          discountCode={treasureFound.code}
          discountAmount={treasureFound.discount}
        />
      )}

      {/* Friend Review Modal */}
      {selectedProduct && (
        <FriendReview
          isOpen={showFriendReview}
          onClose={() => setShowFriendReview(false)}
          productImage={selectedProduct.image}
          productName={selectedProduct.name}
          productPrice={selectedProduct.price}
        />
      )}

      {/* Buy Back Program */}
      <BuyBackProgram
        isOpen={showBuyBack}
        onClose={() => setShowBuyBack(false)}
        onCreditsAdded={handleCreditsAdded}
      />
    </div>
  );
}