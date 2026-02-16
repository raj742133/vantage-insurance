import React, { useRef } from 'react';
import { motion, useInView, useScroll, useTransform } from 'framer-motion';
import { VantageLogo } from '../components/Branding';
import {
  ShieldAlert,
  FileCheck,
  TrendingUp,
  ArrowRight,
  Sparkles,
  Zap,
  Lock,
  BarChart3,
  CheckCircle2,
} from 'lucide-react';
import { cn } from '../components/UIComponents';

interface LandingPageProps {
  onGetStarted: () => void;
  isDarkMode: boolean;
}

const fadeUp = {
  initial: { opacity: 0, y: 40 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.6, ease: [0.22, 1, 0.36, 1] },
};

const stagger = (i: number) => ({ delay: 0.1 * i, ...fadeUp.transition });

export function LandingPage({ onGetStarted, isDarkMode }: LandingPageProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const heroRef = useRef<HTMLDivElement>(null);
  const featuresRef = useRef<HTMLDivElement>(null);
  const bentoRef = useRef<HTMLDivElement>(null);
  const ctaRef = useRef<HTMLDivElement>(null);

  const heroInView = useInView(heroRef, { once: true, amount: 0.3 });
  const featuresInView = useInView(featuresRef, { once: true, amount: 0.2 });
  const bentoInView = useInView(bentoRef, { once: true, amount: 0.2 });
  const ctaInView = useInView(ctaRef, { once: true, amount: 0.5 });

  const { scrollYProgress } = useScroll({ target: containerRef, offset: ['start start', 'end end'] });
  const heroOpacity = useTransform(scrollYProgress, [0, 0.15], [1, 0]);
  const heroScale = useTransform(scrollYProgress, [0, 0.2], [1, 0.92]);
  const heroY = useTransform(scrollYProgress, [0, 0.2], [0, 80]);

  const features = [
    {
      icon: ShieldAlert,
      title: 'Fraud detection',
      desc: 'ML-powered risk scoring and anomaly detection.',
      color: 'from-orange-500 to-amber-600',
      bg: 'bg-orange-500/10 dark:bg-orange-500/20',
      border: 'border-orange-500/20',
    },
    {
      icon: FileCheck,
      title: 'Claims & documents',
      desc: 'Unified queue, document intelligence, and workflows.',
      color: 'from-blue-500 to-indigo-600',
      bg: 'bg-blue-500/10 dark:bg-blue-500/20',
      border: 'border-blue-500/20',
    },
    {
      icon: TrendingUp,
      title: 'Analytics & insights',
      desc: 'Real-time dashboards and trend analysis.',
      color: 'from-emerald-500 to-teal-600',
      bg: 'bg-emerald-500/10 dark:bg-emerald-500/20',
      border: 'border-emerald-500/20',
    },
  ];

  const bentoCards = [
    { label: 'Claims processed', value: '10K+', icon: FileCheck },
    { label: 'Fraud prevented', value: '99%', icon: Lock },
    { label: 'Avg. resolution', value: '< 24h', icon: Zap },
    { label: 'Policy holders', value: '50K+', icon: BarChart3 },
  ];

  return (
    <div
      ref={containerRef}
      className={cn(
        'landing-scroll h-screen w-full font-sans transition-colors duration-500',
        'bg-[#FAFBFC] dark:bg-[#030712] text-gray-900 dark:text-white'
      )}
    >
      {/* Ambient background */}
      <div className="fixed inset-0 pointer-events-none overflow-hidden">
        <div className="absolute inset-0 bg-[linear-gradient(180deg,transparent_0%,rgba(249,115,22,0.03)_50%,transparent_100%)] dark:bg-[linear-gradient(180deg,transparent_0%,rgba(249,115,22,0.06)_50%,transparent_100%)]" />
        <div className="absolute top-0 left-0 w-full h-full opacity-[0.4] dark:opacity-[0.25] bg-[radial-gradient(ellipse_80%_50%_at_50%_-20%,rgba(249,115,22,0.25),transparent)]" />
        <div className="absolute bottom-0 left-0 w-full h-full opacity-[0.3] dark:opacity-[0.2] bg-[radial-gradient(ellipse_80%_50%_at_50%_120%,rgba(59,130,246,0.2),transparent)]" />
        <div className="absolute top-[-30%] left-[-20%] w-[80%] h-[80%] bg-orange-400/15 dark:bg-orange-500/10 rounded-full blur-[140px] animate-float" />
        <div className="absolute bottom-[-30%] right-[-20%] w-[70%] h-[70%] bg-blue-400/15 dark:bg-blue-600/10 rounded-full blur-[120px] animate-float" style={{ animationDelay: '2s' }} />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[90%] h-[90%] bg-violet-300/10 dark:bg-violet-500/5 rounded-full blur-[100px] animate-float" style={{ animationDelay: '1s' }} />
        {/* Grid overlay */}
        <div
          className="absolute inset-0 bg-[linear-gradient(rgba(0,0,0,0.03)_1px,transparent_1px),linear-gradient(90deg,rgba(0,0,0,0.03)_1px,transparent_1px)] dark:bg-[linear-gradient(rgba(255,255,255,0.02)_1px,transparent_1px),linear-gradient(90deg,rgba(255,255,255,0.02)_1px,transparent_1px)] bg-[size:64px_64px] animate-grid-pulse"
          style={{ maskImage: 'linear-gradient(transparent, black 20%, black 80%, transparent)' }}
        />
      </div>

      {/* Hero */}
      <section ref={heroRef} className="relative z-10 min-h-screen flex flex-col items-center justify-center px-6 pt-20 pb-32">
        <motion.div
          style={{ opacity: heroOpacity, scale: heroScale, y: heroY }}
          className="flex flex-col items-center text-center max-w-4xl mx-auto"
        >
          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={heroInView ? { opacity: 1, scale: 1 } : {}}
            transition={{ duration: 0.8, ease: [0.22, 1, 0.36, 1] }}
            className="mb-8"
          >
            <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-white/80 dark:bg-white/5 border border-gray-200/80 dark:border-white/10 backdrop-blur-xl shadow-lg shadow-gray-200/50 dark:shadow-none mb-8">
              <Sparkles className="w-4 h-4 text-orange-500" />
              <span className="text-sm font-medium text-gray-600 dark:text-gray-400">Intelligent claims platform</span>
            </div>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 24 }}
            animate={heroInView ? { opacity: 1, y: 0 } : {}}
            transition={{ delay: 0.1, duration: 0.7, ease: [0.22, 1, 0.36, 1] }}
            className="mb-6"
          >
            <VantageLogo size={96} className="mx-auto drop-shadow-2xl" />
          </motion.div>

          <motion.h1
            initial={{ opacity: 0, y: 28 }}
            animate={heroInView ? { opacity: 1, y: 0 } : {}}
            transition={{ delay: 0.2, duration: 0.7, ease: [0.22, 1, 0.36, 1] }}
            className={cn(
              'text-5xl sm:text-6xl md:text-7xl lg:text-8xl font-bold tracking-tighter mb-6',
              'bg-clip-text text-transparent bg-gradient-to-r from-gray-900 via-gray-700 to-gray-500',
              'dark:from-white dark:via-white dark:to-white/80',
              'gradient-text-animated bg-gradient-to-r from-gray-900 via-orange-600 to-gray-800 dark:from-white dark:via-orange-400 dark:to-white/70'
            )}
            style={{ backgroundSize: '200% auto' }}
          >
            Vantage
          </motion.h1>

          <motion.p
            initial={{ opacity: 0, y: 20 }}
            animate={heroInView ? { opacity: 1, y: 0 } : {}}
            transition={{ delay: 0.35, duration: 0.6 }}
            className="text-lg sm:text-xl md:text-2xl text-gray-500 dark:text-gray-400 font-light max-w-2xl mx-auto leading-relaxed mb-4"
          >
            The intelligent operating system for modern insurance claims.
          </motion.p>

          <motion.p
            initial={{ opacity: 0, y: 16 }}
            animate={heroInView ? { opacity: 1, y: 0 } : {}}
            transition={{ delay: 0.45, duration: 0.6 }}
            className="text-sm sm:text-base text-gray-400 dark:text-gray-500 max-w-xl mx-auto mb-14"
          >
            Streamline adjudication, detect fraud, and give policy holders a clear view of their coverage—all in one place.
          </motion.p>

          <motion.button
            onClick={onGetStarted}
            initial={{ opacity: 0, y: 16 }}
            animate={heroInView ? { opacity: 1, y: 0 } : {}}
            transition={{ delay: 0.55, duration: 0.5 }}
            whileHover={{ scale: 1.03, boxShadow: '0 25px 50px -12px rgba(249, 115, 22, 0.35)' }}
            whileTap={{ scale: 0.98 }}
            className={cn(
              'group inline-flex items-center gap-3 px-10 py-5 rounded-2xl text-lg font-semibold',
              'bg-gradient-to-r from-orange-500 to-orange-600 hover:from-orange-400 hover:to-orange-500',
              'text-white shadow-xl shadow-orange-500/25 transition-all duration-300',
              'border border-orange-400/30'
            )}
          >
            Get started
            <ArrowRight size={22} strokeWidth={2.5} className="group-hover:translate-x-1 transition-transform" />
          </motion.button>
        </motion.div>

        <motion.div
          initial={{ opacity: 0 }}
          animate={heroInView ? { opacity: 1 } : {}}
          transition={{ delay: 0.9, duration: 0.8 }}
          className="absolute bottom-12 left-1/2 -translate-x-1/2 flex flex-col items-center gap-2 text-gray-400 dark:text-gray-500"
        >
          <span className="text-xs font-medium uppercase tracking-widest">Scroll to explore</span>
          <motion.div
            animate={{ y: [0, 8, 0] }}
            transition={{ duration: 2, repeat: Infinity, ease: 'easeInOut' }}
            className="w-6 h-10 rounded-full border-2 border-current flex justify-center pt-2"
          >
            <span className="w-1.5 h-1.5 rounded-full bg-current" />
          </motion.div>
        </motion.div>
      </section>

      {/* Features */}
      <section ref={featuresRef} className="relative z-10 py-28 px-6">
        <div className="max-w-6xl mx-auto">
          <motion.h2
            initial={{ opacity: 0, y: 30 }}
            animate={featuresInView ? { opacity: 1, y: 0 } : {}}
            transition={{ duration: 0.6 }}
            className="text-3xl sm:text-4xl md:text-5xl font-bold text-center mb-4 text-gray-900 dark:text-white"
          >
            Built for the future of claims
          </motion.h2>
          <motion.p
            initial={{ opacity: 0, y: 20 }}
            animate={featuresInView ? { opacity: 1, y: 0 } : {}}
            transition={{ delay: 0.1, duration: 0.6 }}
            className="text-center text-gray-500 dark:text-gray-400 max-w-2xl mx-auto mb-16"
          >
            One platform for adjudication, fraud detection, and policy holder experience.
          </motion.p>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {features.map((f, i) => (
              <motion.div
                key={f.title}
                initial={{ opacity: 0, y: 50 }}
                animate={featuresInView ? { opacity: 1, y: 0 } : {}}
                transition={{ delay: 0.15 + i * 0.12, duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
                whileHover={{ y: -8, transition: { duration: 0.25 } }}
                className={cn(
                  'group relative rounded-3xl p-8 border backdrop-blur-xl',
                  'bg-white/70 dark:bg-white/5 border-gray-200/60 dark:border-white/10',
                  'shadow-xl shadow-gray-200/40 dark:shadow-none',
                  f.border
                )}
              >
                <div className={cn('w-14 h-14 rounded-2xl flex items-center justify-center mb-6 bg-gradient-to-br', f.color, 'text-white shadow-lg group-hover:scale-110 transition-transform duration-300')}>
                  <f.icon size={28} strokeWidth={1.8} />
                </div>
                <h3 className="text-xl font-bold text-gray-900 dark:text-white mb-2">{f.title}</h3>
                <p className="text-gray-500 dark:text-gray-400 leading-relaxed">{f.desc}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Bento / Stats */}
      <section ref={bentoRef} className="relative z-10 py-20 px-6">
        <div className="max-w-5xl mx-auto">
          <motion.div
            initial={{ opacity: 0, y: 40 }}
            animate={bentoInView ? { opacity: 1, y: 0 } : {}}
            transition={{ duration: 0.6 }}
            className="grid grid-cols-2 md:grid-cols-4 gap-4 md:gap-6"
          >
            {bentoCards.map((card, i) => (
              <motion.div
                key={card.label}
                initial={{ opacity: 0, scale: 0.95 }}
                animate={bentoInView ? { opacity: 1, scale: 1 } : {}}
                transition={{ delay: 0.1 * i, duration: 0.5 }}
                className={cn(
                  'rounded-2xl p-6 md:p-8 border backdrop-blur-xl',
                  'bg-white/60 dark:bg-white/5 border-gray-200/50 dark:border-white/10',
                  'shadow-lg shadow-gray-200/30 dark:shadow-none'
                )}
              >
                <card.icon className="w-8 h-8 text-orange-500 dark:text-orange-400 mb-3" />
                <div className="text-2xl md:text-3xl font-bold text-gray-900 dark:text-white mb-1">{card.value}</div>
                <div className="text-sm text-gray-500 dark:text-gray-400">{card.label}</div>
              </motion.div>
            ))}
          </motion.div>
        </div>
      </section>

      {/* CTA */}
      <section ref={ctaRef} className="relative z-10 py-28 px-6">
        <div className="max-w-3xl mx-auto text-center">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            animate={ctaInView ? { opacity: 1, y: 0 } : {}}
            transition={{ duration: 0.6 }}
            className={cn(
              'rounded-[2rem] p-12 md:p-16 border backdrop-blur-xl',
              'bg-gradient-to-br from-orange-500/10 to-blue-500/10 dark:from-orange-500/20 dark:to-blue-600/20',
              'border-orange-500/20 dark:border-white/10',
              'shadow-2xl shadow-orange-500/10 dark:shadow-none'
            )}
          >
            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              animate={ctaInView ? { opacity: 1, scale: 1 } : {}}
              transition={{ delay: 0.15 }}
              className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-orange-500 text-white mb-6"
            >
              <CheckCircle2 size={32} />
            </motion.div>
            <h2 className="text-2xl sm:text-3xl md:text-4xl font-bold text-gray-900 dark:text-white mb-4">
              Ready to transform your claims?
            </h2>
            <p className="text-gray-500 dark:text-gray-400 mb-10 max-w-md mx-auto">
              Join teams who use Vantage to process claims faster and prevent fraud with confidence.
            </p>
            <motion.button
              onClick={onGetStarted}
              initial={{ opacity: 0, y: 12 }}
              animate={ctaInView ? { opacity: 1, y: 0 } : {}}
              transition={{ delay: 0.25 }}
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              className={cn(
                'inline-flex items-center gap-3 px-10 py-5 rounded-2xl text-lg font-semibold',
                'bg-gradient-to-r from-orange-500 to-orange-600 hover:from-orange-400 hover:to-orange-500',
                'text-white shadow-xl shadow-orange-500/25'
              )}
            >
              Get started
              <ArrowRight size={22} strokeWidth={2.5} />
            </motion.button>
          </motion.div>
        </div>
      </section>
    </div>
  );
}
