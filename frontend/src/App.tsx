import { useState } from 'react'

function App() {
  const [view, setView] = useState<'login' | 'dashboard'>('login')

  return (
    <div className="min-h-screen bg-gray-50">
      {view === 'login' ? (
        <LoginPage onLogin={() => setView('dashboard')} />
      ) : (
        <Dashboard />
      )}
    </div>
  )
}

function LoginPage({ onLogin }: { onLogin: () => void }) {
  return (
    <div className="flex min-h-screen items-center justify-center">
      <div className="w-full max-w-md space-y-8 rounded-lg bg-white p-8 shadow-lg">
        <div className="text-center">
          <h1 className="text-3xl font-bold text-gray-900">AutoList AI</h1>
          <p className="mt-2 text-gray-600">Marketplace Listing Automation</p>
        </div>

        <div className="space-y-4">
          <input
            type="email"
            placeholder="Email"
            className="w-full rounded-lg border border-gray-300 px-4 py-2"
          />
          <input
            type="password"
            placeholder="Password"
            className="w-full rounded-lg border border-gray-300 px-4 py-2"
          />
          <button
            onClick={onLogin}
            className="w-full rounded-lg bg-blue-600 px-4 py-2 text-white hover:bg-blue-700"
          >
            Sign In
          </button>
        </div>

        <p className="text-center text-sm text-gray-600">
          Demo: Use any credentials to login
        </p>
      </div>
    </div>
  )
}

function Dashboard() {
  const [activeTab, setActiveTab] = useState<'products' | 'cxo'>('products')

  return (
    <div className="min-h-screen bg-gray-50">
      <nav className="bg-white shadow">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="flex h-16 justify-between">
            <div className="flex">
              <div className="flex flex-shrink-0 items-center">
                <h1 className="text-xl font-bold">AutoList AI</h1>
              </div>
            </div>
          </div>
        </div>
      </nav>

      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <div className="mb-6 flex space-x-4 border-b">
          <button
            onClick={() => setActiveTab('products')}
            className={`px-4 py-2 ${
              activeTab === 'products'
                ? 'border-b-2 border-blue-600 text-blue-600'
                : 'text-gray-600'
            }`}
          >
            Products
          </button>
          <button
            onClick={() => setActiveTab('cxo')}
            className={`px-4 py-2 ${
              activeTab === 'cxo'
                ? 'border-b-2 border-blue-600 text-blue-600'
                : 'text-gray-600'
            }`}
          >
            CXO Insights
          </button>
        </div>

        {activeTab === 'products' ? <ProductsList /> : <CXOPanel />}
      </div>
    </div>
  )
}

function ProductsList() {
  return (
    <div className="space-y-4">
      <div className="flex justify-between">
        <h2 className="text-2xl font-bold">Products</h2>
        <button className="rounded-lg bg-blue-600 px-4 py-2 text-white hover:bg-blue-700">
          Connect Shopify Store
        </button>
      </div>

      <div className="rounded-lg bg-white p-6 shadow">
        <div className="space-y-4">
          {[1, 2, 3].map((i) => (
            <div key={i} className="flex items-center justify-between border-b pb-4">
              <div>
                <h3 className="font-semibold">Sample Product {i}</h3>
                <p className="text-sm text-gray-600">SKU: SKU-{1000 + i}</p>
              </div>
              <div className="flex space-x-2">
                <button className="rounded bg-blue-100 px-3 py-1 text-sm text-blue-700">
                  Enrich
                </button>
                <button className="rounded bg-green-100 px-3 py-1 text-sm text-green-700">
                  Generate Listing
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

function CXOPanel() {
  return (
    <div className="space-y-4">
      <h2 className="text-2xl font-bold">Executive Insights</h2>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <div className="rounded-lg bg-white p-6 shadow">
          <h3 className="text-sm font-semibold text-gray-600">Total Products</h3>
          <p className="mt-2 text-3xl font-bold">127</p>
        </div>
        <div className="rounded-lg bg-white p-6 shadow">
          <h3 className="text-sm font-semibold text-gray-600">Validated</h3>
          <p className="mt-2 text-3xl font-bold">95</p>
        </div>
        <div className="rounded-lg bg-white p-6 shadow">
          <h3 className="text-sm font-semibold text-gray-600">Success Rate</h3>
          <p className="mt-2 text-3xl font-bold">85%</p>
        </div>
      </div>

      <div className="rounded-lg bg-white p-6 shadow">
        <h3 className="mb-4 text-lg font-semibold">Recommendations</h3>
        <ul className="space-y-2">
          <li className="flex items-start">
            <span className="mr-2 text-blue-600">•</span>
            <span>Focus on expanding Electronics category with 5-10 new SKUs</span>
          </li>
          <li className="flex items-start">
            <span className="mr-2 text-blue-600">•</span>
            <span>Improve product attribute completeness to reduce rejection rate</span>
          </li>
          <li className="flex items-start">
            <span className="mr-2 text-blue-600">•</span>
            <span>Increase investment in marketplace advertising for underperforming categories</span>
          </li>
        </ul>
      </div>
    </div>
  )
}

export default App
