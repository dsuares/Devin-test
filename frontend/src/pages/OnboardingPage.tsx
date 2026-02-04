import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { api } from '../api';
import { Property, UserRole } from '../types';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Building2, Users, Home, Plus } from 'lucide-react';

export function OnboardingPage() {
  const { user, setUser, refreshUser } = useAuth();
  const navigate = useNavigate();
  const [step, setStep] = useState<'role' | 'property'>('role');
  const [selectedRole, setSelectedRole] = useState<UserRole | null>(null);
  const [properties, setProperties] = useState<Property[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const [propertyName, setPropertyName] = useState('');
  const [propertyAddress, setPropertyAddress] = useState('');
  const [splitUtilities, setSplitUtilities] = useState(false);

  useEffect(() => {
    if (user?.role) {
      navigate('/');
    }
  }, [user, navigate]);

  useEffect(() => {
    if (step === 'property') {
      loadProperties();
    }
  }, [step]);

  const loadProperties = async () => {
    try {
      const response = await api.listProperties();
      setProperties(response.properties);
    } catch (err) {
      console.error('Failed to load properties:', err);
    }
  };

  const handleRoleSelect = async (role: UserRole) => {
    setLoading(true);
    setError('');
    try {
      const updatedUser = await api.setRole(role);
      setUser(updatedUser);
      setSelectedRole(role);
      setStep('property');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to set role');
    } finally {
      setLoading(false);
    }
  };

  const handleCreateProperty = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      await api.createProperty(propertyName, propertyAddress, splitUtilities);
      await refreshUser();
      navigate('/');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create property');
    } finally {
      setLoading(false);
    }
  };

  const handleJoinProperty = async (propertyId: number) => {
    setLoading(true);
    setError('');
    try {
      await api.joinProperty(propertyId);
      await refreshUser();
      navigate('/');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to join property');
    } finally {
      setLoading(false);
    }
  };

  if (step === 'role') {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50 px-4">
        <Card className="w-full max-w-lg">
          <CardHeader className="text-center">
            <CardTitle className="text-2xl font-bold">Welcome, {user?.username}!</CardTitle>
            <CardDescription>How will you be using this platform?</CardDescription>
          </CardHeader>
          <CardContent>
            {error && (
              <div className="bg-red-50 text-red-600 p-3 rounded-md text-sm mb-4">
                {error}
              </div>
            )}
            <div className="grid grid-cols-2 gap-4">
              <button
                onClick={() => handleRoleSelect('landlord')}
                disabled={loading}
                className="p-6 border-2 rounded-lg hover:border-blue-500 hover:bg-blue-50 transition-all flex flex-col items-center gap-3 disabled:opacity-50"
              >
                <Building2 className="w-12 h-12 text-blue-600" />
                <span className="font-semibold text-lg">Landlord</span>
                <span className="text-sm text-gray-500 text-center">
                  Manage properties and track payments
                </span>
              </button>
              <button
                onClick={() => handleRoleSelect('tenant')}
                disabled={loading}
                className="p-6 border-2 rounded-lg hover:border-green-500 hover:bg-green-50 transition-all flex flex-col items-center gap-3 disabled:opacity-50"
              >
                <Users className="w-12 h-12 text-green-600" />
                <span className="font-semibold text-lg">Tenant</span>
                <span className="text-sm text-gray-500 text-center">
                  Submit payments and track history
                </span>
              </button>
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  if (selectedRole === 'landlord') {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50 px-4 py-8">
        <Card className="w-full max-w-2xl">
          <CardHeader className="text-center">
            <CardTitle className="text-2xl font-bold">Set Up Your Property</CardTitle>
            <CardDescription>Create a new property or join an existing one</CardDescription>
          </CardHeader>
          <CardContent>
            {error && (
              <div className="bg-red-50 text-red-600 p-3 rounded-md text-sm mb-4">
                {error}
              </div>
            )}
            <Tabs defaultValue="create" className="w-full">
              <TabsList className="grid w-full grid-cols-2">
                <TabsTrigger value="create">Create New Property</TabsTrigger>
                <TabsTrigger value="join">Join Existing Property</TabsTrigger>
              </TabsList>
              <TabsContent value="create" className="mt-4">
                <form onSubmit={handleCreateProperty} className="space-y-4">
                  <div className="space-y-2">
                    <Label htmlFor="propertyName">Property Name</Label>
                    <Input
                      id="propertyName"
                      value={propertyName}
                      onChange={(e) => setPropertyName(e.target.value)}
                      placeholder="e.g., Sunset Apartments"
                      required
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="propertyAddress">Address</Label>
                    <Input
                      id="propertyAddress"
                      value={propertyAddress}
                      onChange={(e) => setPropertyAddress(e.target.value)}
                      placeholder="123 Main Street, City, State"
                      required
                    />
                  </div>
                  <div className="flex items-center space-x-2">
                    <input
                      type="checkbox"
                      id="splitUtilities"
                      checked={splitUtilities}
                      onChange={(e) => setSplitUtilities(e.target.checked)}
                      className="w-4 h-4 rounded border-gray-300"
                    />
                    <Label htmlFor="splitUtilities" className="text-sm font-normal">
                      Split utilities by tenant (each tenant pays their share separately)
                    </Label>
                  </div>
                  <Button type="submit" className="w-full" disabled={loading}>
                    <Plus className="w-4 h-4 mr-2" />
                    {loading ? 'Creating...' : 'Create Property'}
                  </Button>
                </form>
              </TabsContent>
              <TabsContent value="join" className="mt-4">
                {properties.length === 0 ? (
                  <div className="text-center py-8 text-gray-500">
                    <Home className="w-12 h-12 mx-auto mb-3 opacity-50" />
                    <p>No properties available to join</p>
                    <p className="text-sm">Create a new property to get started</p>
                  </div>
                ) : (
                  <div className="space-y-3">
                    {properties.map((property) => (
                      <div
                        key={property.id}
                        className="p-4 border rounded-lg flex justify-between items-center hover:bg-gray-50"
                      >
                        <div>
                          <h3 className="font-semibold">{property.name}</h3>
                          <p className="text-sm text-gray-500">{property.address}</p>
                          <p className="text-xs text-gray-400">
                            {property.landlord_ids.length} landlord(s), {property.tenant_ids.length} tenant(s)
                          </p>
                        </div>
                        <Button
                          onClick={() => handleJoinProperty(property.id)}
                          disabled={loading}
                          variant="outline"
                        >
                          Join
                        </Button>
                      </div>
                    ))}
                  </div>
                )}
              </TabsContent>
            </Tabs>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 px-4 py-8">
      <Card className="w-full max-w-2xl">
        <CardHeader className="text-center">
          <CardTitle className="text-2xl font-bold">Join a Property</CardTitle>
          <CardDescription>Select a property to join as a tenant</CardDescription>
        </CardHeader>
        <CardContent>
          {error && (
            <div className="bg-red-50 text-red-600 p-3 rounded-md text-sm mb-4">
              {error}
            </div>
          )}
          {properties.length === 0 ? (
            <div className="text-center py-8 text-gray-500">
              <Home className="w-12 h-12 mx-auto mb-3 opacity-50" />
              <p>No properties available</p>
              <p className="text-sm">Please wait for a landlord to create a property</p>
            </div>
          ) : (
            <div className="space-y-3">
              {properties.map((property) => (
                <div
                  key={property.id}
                  className="p-4 border rounded-lg flex justify-between items-center hover:bg-gray-50"
                >
                  <div>
                    <h3 className="font-semibold">{property.name}</h3>
                    <p className="text-sm text-gray-500">{property.address}</p>
                    <p className="text-xs text-gray-400">
                      {property.split_utilities ? 'Split utilities' : 'Lump sum utilities'}
                    </p>
                  </div>
                  <Button
                    onClick={() => handleJoinProperty(property.id)}
                    disabled={loading}
                  >
                    Join Property
                  </Button>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
