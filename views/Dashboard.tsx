import React, { useState, useEffect } from 'react';
import { Card, Skeleton, Button, Badge, Modal } from '../components/UIComponents';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, Legend } from 'recharts';
import { REVENUE_DATA, RISK_DISTRIBUTION } from '../constants';
import { ArrowUpRight, ArrowDownRight, ShieldAlert, Activity, Zap, Sparkles, Download, Share2, FileText, ChevronRight } from 'lucide-react';
import { cn } from '../components/UIComponents';
import { motion } from 'framer-motion';

const StatCard = ({ title, value, change, icon: Icon, trend, isLoading }: any) => {
  const isPositive = trend === 'up';

  if (isLoading) {
    return (
      <div className="h-[160px] bg-white/40 dark:bg-white/5 backdrop-blur-xl border border-white/40 dark:border-white/10 rounded-[24px] p-6 shadow-2xl">
        <Skeleton className="w-10 h-10 rounded-lg mb-4" />
        <Skeleton className="w-24 h-8 mb-2" />
        <Skeleton className="w-16 h-4" />
      </div>
    );
  }

  return (
    <motion.div
      whileHover={{ y: -4, scale: 1.02 }}
      transition={{ type: "spring", stiffness: 400, damping: 25 }}
      className="group relative h-[160px] bg-white/60 dark:bg-[#1C1C1E]/40 backdrop-blur-2xl border border-white/60 dark:border-white/10 rounded-[24px] p-6 shadow-[0_20px_50px_rgba(0,0,0,0.04)] dark:shadow-none flex flex-col justify-between hover:shadow-[0_0_50px_rgba(249,115,22,0.6),0_20px_80px_rgba(249,115,22,0.3)] hover:border-orange-500/50 hover:bg-white/80 dark:hover:bg-[#1C1C1E]/60 transition-all duration-300"
    >
      <div className="flex justify-between items-start">
        <div className="p-2.5 rounded-xl bg-orange-500/10 text-orange-600 dark:text-orange-400 group-hover:scale-110 transition-transform duration-300">
          <Icon size={20} strokeWidth={2.5} />
        </div>
        <div className={cn(
          "flex items-center gap-1 px-2 py-1 rounded-full text-[10px] font-black tracking-tighter uppercase transition-colors duration-300",
          isPositive
            ? "bg-emerald-500/10 text-emerald-600 border border-emerald-500/20"
            : "bg-rose-500/10 text-rose-600 border border-rose-500/20"
        )}>
          {isPositive ? <ArrowUpRight size={10} /> : <ArrowDownRight size={10} />}
          {change}
        </div>
      </div>

      <div>
        <h3 className="text-3xl font-black text-gray-900 dark:text-white tracking-tighter leading-none mb-1.5">{value}</h3>
        <p className="text-[10px] font-black text-gray-400 uppercase tracking-widest">{title}</p>
      </div>
    </motion.div>
  );
};

const CustomTooltip = ({ active, payload, label, chartMode }: any) => {
  if (active && payload && payload.length) {
    const value = payload[0].value;
    const displayValue = chartMode === 'volume' 
      ? value.toLocaleString() 
      : value.toLocaleString('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 });
    const unit = chartMode === 'volume' ? 'Claims' : 'Total Value';
    
    return (
      <div className="bg-gray-900/95 dark:bg-black/90 backdrop-blur-md border border-white/10 p-4 rounded-2xl shadow-2xl">
        <p className="text-[10px] font-black text-orange-500 uppercase tracking-widest mb-1.5">{label}</p>
        <div className="flex flex-col gap-1">
          <p className="text-lg font-black text-white">
            {displayValue} <span className="text-[10px] text-gray-400 font-bold uppercase">{unit}</span>
          </p>
          <div className="w-full h-1 bg-white/10 rounded-full overflow-hidden mt-1">
            <div className="h-full bg-orange-500 w-2/3" />
          </div>
        </div>
      </div>
    );
  }
  return null;
};

export const Dashboard = ({ onNavigate }: { onNavigate: (tab: string) => void }) => {
  const [chartMode, setChartMode] = useState<'volume' | 'value'>('volume');
  const [isLoading, setIsLoading] = useState(true);
  const [claims, setClaims] = useState<any[]>([]); // Use any[] or Claim[] depending on available types

  const [loadError, setLoadError] = useState<string | null>(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        setLoadError(null);
        const data = await import('../src/api/endpoints').then(mod => mod.fetchClaims());
        console.log('Fetched claims:', data);
        setClaims(data || []);
      } catch (err: any) {
        console.error("Failed to load claims for dashboard", err);
        setLoadError(err?.response?.data?.detail || 'Failed to connect to backend. Is the server running on port 8000?');
      } finally {
        setIsLoading(false);
      }
    };

    fetchData();
  }, []);


  // Transform real claims data into time-series throughput data
  const generateThroughputData = () => {
    console.log('Generating throughput data. Claims count:', claims?.length);
    
    if (!claims || claims.length === 0) {
      console.log('No claims data, using fallback REVENUE_DATA');
      // Fallback to mock data if no claims available
      const fallback = REVENUE_DATA.map(d => ({
        name: d.name,
        volume: d.value,
        value: d.value * 125,
      }));
      console.log('Fallback data:', fallback);
      return fallback;
    }

    // Group claims by date (last 14 days)
    const now = new Date();
    const last14Days: { [key: string]: { volume: number; value: number; date: Date } } = {};
    
    // Initialize last 14 days
    for (let i = 13; i >= 0; i--) {
      const date = new Date(now);
      date.setDate(date.getDate() - i);
      const key = date.toISOString().split('T')[0];
      last14Days[key] = { volume: 0, value: 0, date };
    }

    // Count claims per day
    claims.forEach((claim: any) => {
      const claimDate = new Date(claim.date);
      const key = claimDate.toISOString().split('T')[0];
      
      if (last14Days[key]) {
        last14Days[key].volume += 1;
        last14Days[key].value += Number(claim.amount) || 0;
      }
    });

    // Convert to array and format for chart
    const result = Object.entries(last14Days).map(([key, data]) => ({
      name: data.date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
      volume: data.volume,
      value: data.value,
    }));
    
    console.log('Generated throughput data:', result);
    return result;
  };

  const { throughputData, processingTime, autoApprovalRate } = !isLoading ? (() => {
    // 1. Throughput Data
    const tData = generateThroughputData();

    // 2. Processing Time (Avg days for Approved/Rejected/Paid claims)
    // using updated_at - created_at. If updated_at missing, use date.
    // Filter for resolved claims
    const resolvedClaims = claims.filter((c: any) => 
      ['Approved', 'Rejected', 'Paid'].includes(c.status)
    );
    
    let avgProcessingTime = 0;
    if (resolvedClaims.length > 0) {
      const totalTimeMs = resolvedClaims.reduce((acc: number, claim: any) => {
        const start = new Date(claim.created_at || claim.date).getTime();
        const end = new Date(claim.updated_at || claim.date).getTime(); 
        return acc + Math.max(0, end - start);
      }, 0);
      // If total time is 0 (missing updated_at), fall back to age logic for resolved claims too as proxy
      if (totalTimeMs === 0) {
         const now = new Date().getTime();
         const totalAge = resolvedClaims.reduce((acc: number, c: any) => acc + (now - new Date(c.date).getTime()), 0);
         avgProcessingTime = totalAge / resolvedClaims.length / (1000 * 60 * 60 * 24);
      } else {
         avgProcessingTime = totalTimeMs / resolvedClaims.length / (1000 * 60 * 60 * 24); 
      }
    } else {
       if (claims.length > 0) {
         const now = new Date().getTime();
         const totalAge = claims.reduce((acc: number, c: any) => acc + (now - new Date(c.date).getTime()), 0);
         avgProcessingTime = totalAge / claims.length / (1000 * 60 * 60 * 24);
       }
    }

    // 3. Auto-Approval Rate
    // Claims that are Approved AND Low Risk
    const totalProcessed = claims.filter(c => ['Approved', 'Rejected', 'Paid'].includes(c.status)).length;
    const autoApproved = claims.filter(c => c.status === 'Approved' && c.riskLevel === 'Low').length;
    
    // If we have processed claims, calc rate based on those? Or based on total volume?
    // "Auto-Approval" usually implies rate against ALL incoming. 
    // But maybe rate against ALL Approved?
    // Let's use: (Auto Approved) / (Total Claims) for "System Auto-Approval Rate"
    // Or (Auto Approved) / (Total Decisions)
    // Let's use relative to Total Claims to show efficiency of pipe.
    const approvalRate = claims.length > 0 ? (autoApproved / claims.length) * 100 : 0;

    return {
      throughputData: tData,
      processingTime: avgProcessingTime,
      autoApprovalRate: approvalRate
    };
  })() : { throughputData: [], processingTime: 0, autoApprovalRate: 0 };
  
  const chartData = throughputData.map(d => ({
    name: d.name,
    primary: chartMode === 'volume' ? d.volume : d.value,
  }));
  
  console.log('Final chart data for rendering:', chartData, 'isLoading:', isLoading);

  const HIGH_CONTRAST_COLORS = ['#34A853', '#FBBC04', '#EA4335', '#64748B'];

  return (
    <div className="p-8 space-y-8 max-w-[1600px] mx-auto h-full flex flex-col overflow-y-auto custom-scrollbar">
      {/* Header Section */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-end gap-6 shrink-0">
        <div>
          <h1 className="text-5xl font-black text-gray-900 dark:text-white tracking-tighter mb-2">Operations Center</h1>
          <p className="text-lg text-gray-500 font-medium max-w-xl">Intelligent hub for real-time risk assessment and operational throughput monitoring.</p>
        </div>
        <div className="flex gap-3">
          <div className="h-12 flex items-center gap-3 px-5 py-2 bg-emerald-500/10 rounded-xl border border-emerald-500/20">
            <span className="relative flex h-2.5 w-2.5">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-500"></span>
            </span>
            <span className="text-[10px] font-black text-emerald-600 dark:text-emerald-400 uppercase tracking-[0.15em]">Live Network</span>
          </div>
        </div>
      </div>

      {/* Metrics Row - Strict 4 Column Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-[24px] shrink-0">
        <StatCard title="Total Claims" value={claims.length.toLocaleString()} change="12.5% UP" icon={Activity} trend="up" isLoading={isLoading} />
        <StatCard
          title="Fraud Prevented"
          value={claims.filter(c => c.status === 'Rejected').reduce((acc, curr) => acc + (Number(curr.amount) || 0), 0).toLocaleString('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 })}
          change="8.2% UP"
          icon={ShieldAlert}
          trend="up"
          isLoading={isLoading}
        />
        <StatCard 
          title="Processing Time" 
          value={`${processingTime.toFixed(1)}d`} 
          change="Real-time Avg" 
          icon={Zap} 
          trend="down" 
          isLoading={isLoading} 
        />
        <StatCard 
          title="Auto-Approval" 
          value={`${autoApprovalRate.toFixed(1)}%`} 
          change="Of Total Volume" 
          icon={Sparkles} 
          trend="up" 
          isLoading={isLoading} 
        />
      </div>

      {/* Error Banner */}
      {loadError && !isLoading && (
        <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-900/40 rounded-2xl p-6 text-center">
          <p className="text-red-600 dark:text-red-400 font-bold mb-1">Unable to load live data</p>
          <p className="text-red-400 dark:text-red-500 text-sm">{loadError}</p>
        </div>
      )}

      {/* Main Charts & Queue Grid */}
      <div className="mb-8">
        {/* Claims Volume Area Chart */}
        <div>
          <Card className="flex flex-col p-8 bg-white/60 dark:bg-[#1C1C1E]/40 backdrop-blur-2xl border border-white/60 dark:border-white/10 shadow-[0_20px_50px_rgba(0,0,0,0.04)] h-auto">
            <div className="flex justify-between items-center mb-6 shrink-0">
              <div>
                <h3 className="text-xl font-black text-gray-900 dark:text-white tracking-tight">System Throughput</h3>
                <p className="text-xs text-gray-500 font-medium mt-1 uppercase tracking-widest">Real-Time Claims Processing (Last 14 Days)</p>
              </div>
              <div className="flex bg-gray-100 dark:bg-black/20 p-1 rounded-xl border border-gray-200 dark:border-white/10">
                {['volume', 'value'].map(mode => (
                  <button
                    key={mode}
                    onClick={() => setChartMode(mode as any)}
                    className={cn(
                      "px-4 py-1.5 text-[10px] font-black uppercase tracking-widest rounded-lg transition-all",
                      chartMode === mode
                        ? "bg-white dark:bg-gray-800 shadow-md text-gray-900 dark:text-white"
                        : "text-gray-400 hover:text-gray-600 dark:hover:text-gray-300"
                    )}
                  >
                    {mode}
                  </button>
                ))}
              </div>
            </div>

            <div className="w-full" style={{ height: '400px' }}>
              {isLoading ? (
                <div className="flex items-center justify-center h-full">
                  <div className="text-center">
                    <Skeleton className="w-full h-[350px] rounded-xl" />
                    <p className="text-sm text-gray-400 mt-4">Loading claims data...</p>
                  </div>
                </div>
              ) : chartData && chartData.length > 0 ? (
                <ResponsiveContainer width="100%" height={400}>
                  <AreaChart data={chartData} margin={{ top: 10, right: 30, left: 0, bottom: 5 }}>
                    <defs>
                      <linearGradient id="colorPrimary" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#F97316" stopOpacity={0.3} />
                        <stop offset="95%" stopColor="#F97316" stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E2E8F0" opacity={0.3} />
                    <XAxis
                      dataKey="name"
                      axisLine={false}
                      tickLine={false}
                      tick={{ fill: '#94A3B8', fontSize: 10, fontWeight: 800 }}
                      dy={10}
                    />
                    <YAxis
                      axisLine={false}
                      tickLine={false}
                      tick={{ fill: '#94A3B8', fontSize: 10, fontWeight: 800 }}
                    />
                    <Tooltip content={<CustomTooltip chartMode={chartMode} />} cursor={{ stroke: '#F97316', strokeWidth: 2, strokeDasharray: '5 5' }} />
                    <Area
                      type="monotone"
                      dataKey="primary"
                      stroke="#F97316"
                      strokeWidth={4}
                      fillOpacity={1}
                      fill="url(#colorPrimary)"
                      animationDuration={1500}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              ) : (
                <div className="flex items-center justify-center h-full text-gray-500">
                  <div className="text-center">
                    <Activity size={48} className="mx-auto mb-4 opacity-30" />
                    <p className="font-bold">No data available</p>
                    <p className="text-sm">Claims will appear here as they are processed</p>
                  </div>
                </div>
              )}
            </div>
          </Card>
        </div>
      </div>

    </div>
  );
};