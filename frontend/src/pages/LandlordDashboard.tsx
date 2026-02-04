import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { api } from '../api';
import { Property, DashboardData } from '../types';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { LogOut, Settings, ClipboardList, Building2 } from 'lucide-react';

export function LandlordDashboard() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [properties, setProperties] = useState<Property[]>([]);
  const [selectedPropertyId, setSelectedPropertyId] = useState<number | null>(null);
  const [dashboardData, setDashboardData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    loadProperties();
  }, []);

  useEffect(() => {
    if (selectedPropertyId) {
      loadDashboard(selectedPropertyId);
    }
  }, [selectedPropertyId]);

  const loadProperties = async () => {
    try {
      const response = await api.getMyProperties();
      setProperties(response.properties);
      if (response.properties.length > 0) {
        setSelectedPropertyId(response.properties[0].id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load properties');
    } finally {
      setLoading(false);
    }
  };

  const loadDashboard = async (propertyId: number) => {
    try {
      const data = await api.getLandlordDashboard(propertyId);
      setDashboardData(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load dashboard');
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
    }).format(amount);
  };

  const formatMonth = (monthStr: string) => {
    const [year, month] = monthStr.split('-');
    const date = new Date(parseInt(year), parseInt(month) - 1);
    return date.toLocaleDateString('en-US', { month: 'short', year: 'numeric' });
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-gray-500">Loading...</div>
      </div>
    );
  }

  if (properties.length === 0) {
    return (
      <div className="min-h-screen bg-gray-50 p-6">
        <div className="max-w-4xl mx-auto">
          <Card>
            <CardContent className="py-12 text-center">
              <Building2 className="w-16 h-16 mx-auto mb-4 text-gray-400" />
              <h2 className="text-xl font-semibold mb-2">No Properties Yet</h2>
              <p className="text-gray-500 mb-4">Create or join a property to get started</p>
              <Button onClick={() => navigate('/onboarding')}>
                Set Up Property
              </Button>
            </CardContent>
          </Card>
        </div>
      </div>
    );
  }

  const chartData = dashboardData?.monthly_earnings.map((earning) => ({
    month: formatMonth(earning.month),
    Rent: earning.rent_total,
    Utilities: earning.utility_total,
    total: earning.total,
  })) || [];

  const uniqueMonths = [...new Set(dashboardData?.tenant_earnings.map(e => e.month) || [])].sort();
  const uniqueTenants = [...new Set(dashboardData?.tenant_earnings.map(e => e.tenant_username) || [])];

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <h1 className="text-xl font-bold text-gray-900">Landlord Dashboard</h1>
            {properties.length > 0 && (
              <Select
                value={selectedPropertyId?.toString()}
                onValueChange={(value) => setSelectedPropertyId(parseInt(value))}
              >
                <SelectTrigger className="w-64">
                  <SelectValue placeholder="Select property" />
                </SelectTrigger>
                <SelectContent>
                  {properties.map((property) => (
                    <SelectItem key={property.id} value={property.id.toString()}>
                      {property.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            )}
          </div>
          <div className="flex items-center gap-2">
            <Button variant="outline" onClick={() => navigate('/onboarding')}>
              <Settings className="w-4 h-4 mr-2" />
              Manage Properties
            </Button>
            <Button variant="outline" onClick={() => navigate('/review-payments')}>
              <ClipboardList className="w-4 h-4 mr-2" />
              Review Payments
            </Button>
            <Button variant="ghost" onClick={handleLogout}>
              <LogOut className="w-4 h-4 mr-2" />
              Logout
            </Button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 py-6 space-y-6">
        {error && (
          <div className="bg-red-50 text-red-600 p-4 rounded-lg">
            {error}
          </div>
        )}

        {dashboardData && (
          <>
            <Card>
              <CardHeader>
                <CardTitle>Monthly Earnings Overview</CardTitle>
              </CardHeader>
              <CardContent>
                {chartData.length === 0 ? (
                  <div className="h-64 flex items-center justify-center text-gray-500">
                    No payment data yet. Payments will appear here once tenants submit and you accept them.
                  </div>
                ) : (
                  <div className="h-80">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={chartData}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="month" />
                        <YAxis tickFormatter={(value) => `$${value}`} />
                        <Tooltip
                          formatter={(value: number) => formatCurrency(value)}
                          labelFormatter={(label) => `Month: ${label}`}
                          content={({ active, payload, label }) => {
                            if (active && payload && payload.length) {
                              const total = payload.reduce((sum, entry) => sum + (entry.value as number), 0);
                              return (
                                <div className="bg-white p-3 border rounded-lg shadow-lg">
                                  <p className="font-semibold mb-2">{label}</p>
                                  {payload.map((entry, index) => (
                                    <p key={index} style={{ color: entry.color }}>
                                      {entry.name}: {formatCurrency(entry.value as number)}
                                    </p>
                                  ))}
                                  <p className="font-semibold mt-2 pt-2 border-t">
                                    Total: {formatCurrency(total)}
                                  </p>
                                </div>
                              );
                            }
                            return null;
                          }}
                        />
                        <Legend />
                        <Bar dataKey="Rent" stackId="a" fill="#3b82f6" />
                        <Bar dataKey="Utilities" stackId="a" fill="#10b981" />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Earnings by Tenant</CardTitle>
              </CardHeader>
              <CardContent>
                {dashboardData.tenant_earnings.length === 0 ? (
                  <div className="py-8 text-center text-gray-500">
                    No tenant earnings data yet
                  </div>
                ) : (
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Tenant</TableHead>
                        {uniqueMonths.map((month) => (
                          <TableHead key={month} className="text-right">
                            {formatMonth(month)}
                          </TableHead>
                        ))}
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {uniqueTenants.map((tenantName) => (
                        <TableRow key={tenantName}>
                          <TableCell className="font-medium">{tenantName}</TableCell>
                          {uniqueMonths.map((month) => {
                            const earning = dashboardData.tenant_earnings.find(
                              (e) => e.tenant_username === tenantName && e.month === month
                            );
                            const total = (earning?.rent || 0) + (earning?.utility || 0);
                            return (
                              <TableCell key={month} className="text-right">
                                {total > 0 ? formatCurrency(total) : '-'}
                              </TableCell>
                            );
                          })}
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>
                  {dashboardData.property.split_utilities
                    ? 'Utilities by Tenant'
                    : 'Monthly Utility Totals'}
                </CardTitle>
              </CardHeader>
              <CardContent>
                {dashboardData.utility_breakdown.length === 0 ? (
                  <div className="py-8 text-center text-gray-500">
                    No utility data yet
                  </div>
                ) : dashboardData.property.split_utilities ? (
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Tenant</TableHead>
                        <TableHead>Month</TableHead>
                        <TableHead className="text-right">Utility Amount</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {dashboardData.utility_breakdown.map((item, index) => (
                        <TableRow key={index}>
                          <TableCell className="font-medium">{item.tenant_username}</TableCell>
                          <TableCell>{formatMonth(item.month)}</TableCell>
                          <TableCell className="text-right">{formatCurrency(item.utility)}</TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                ) : (
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Month</TableHead>
                        <TableHead className="text-right">Total Utilities</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {dashboardData.utility_breakdown.map((item, index) => (
                        <TableRow key={index}>
                          <TableCell className="font-medium">{formatMonth(item.month)}</TableCell>
                          <TableCell className="text-right">{formatCurrency(item.utility)}</TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Property Details</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <p className="text-sm text-gray-500">Property Name</p>
                    <p className="font-medium">{dashboardData.property.name}</p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-500">Address</p>
                    <p className="font-medium">{dashboardData.property.address}</p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-500">Utility Billing</p>
                    <p className="font-medium">
                      {dashboardData.property.split_utilities ? 'Split by tenant' : 'Lump sum'}
                    </p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-500">Tenants</p>
                    <p className="font-medium">{dashboardData.property.tenant_ids.length}</p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </>
        )}
      </main>
    </div>
  );
}
