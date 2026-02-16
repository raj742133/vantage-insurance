import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { VantageLogo } from '../components/Branding';
import {
  ShieldAlert,
  FileCheck,
  TrendingUp,
  ArrowRight,
  ArrowLeft,
  Sparkles,
  CheckCircle2,
} from 'lucide-react';
import { cn } from '../components/UIComponents';

interface OnboardingPageProps {
  onContinue: () => void;
  onBack: () => void;
  isDarkMode: boolean;
}

const steps = [
  {
    title: 'Welcome to Vantage',
    subtitle: 'The intelligent operating system for modern insurance claims.',
    content: (
      <div className="flex flex-col items-center gap-6 text-center">
        <motion.div
          initial={{ scale: 0.8, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          transition={{ type: 'spring', stiffness: 200, damping: 20 }}
          className="w-24 h-24 rounded-3xl bg-gradient-to-br from-orange-500 to-orange-600 flex items-center justify-center text-white shadow-2xl shadow-orange-500/30"
        >
          <Sparkles size={48} strokeWidth={1.5} />
        </motion.div>
        <p className="text-gray-500 dark:text-gray-400 max-w-md leading-relaxed">
          We help teams adjudicate claims faster, detect fraud with ML, and give policy holders a single place to manage coverage and file claims.
        </p>
      </div>
    ),
  },
  {
    title: 'What you get',
    subtitle: 'One platform for the entire claims lifecycle.',
    content: (
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-6 w-full max-w-2xl mx-auto">
        {[
          { icon: ShieldAlert, label: 'Fraud detection', desc: 'ML-powered risk scoring' },
          { icon: FileCheck, label: 'Claims & docs', desc: 'Unified queue & workflows' },
          { icon: TrendingUp, label: 'Analytics', desc: 'Real-time dashboards' },
        ].map((item, i) => (
          <motion.div
            key={item.label}
            initial={{ opacity: 0, y: 24 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 * i }}
            className={cn(
              'rounded-2xl p-6 border text-center',
              'bg-white/60 dark:bg-white/5 border-gray-200/60 dark:border-white/10 backdrop-blur-xl'
            )}
          >
            <div className="w-12 h-12 rounded-xl bg-orange-500/20 dark:bg-orange-500/30 flex items-center justify-center text-orange-600 dark:text-orange-400 mx-auto mb-3">
              <item.icon size={24} strokeWidth={1.8} />
            </div>
            <div className="font-semibold text-gray-900 dark:text-white mb-1">{item.label}</div>
            <div className="text-sm text-gray-500 dark:text-gray-400">{item.desc}</div>
          </motion.div>
        ))}
      </div>
    ),
  },
  {
    title: "You're all set",
    subtitle: 'Sign in to access your workspace.',
    content: (
      <div className="flex flex-col items-center gap-6 text-center">
        <motion.div
          initial={{ scale: 0 }}
          animate={{ scale: 1 }}
          transition={{ type: 'spring', stiffness: 200, damping: 15 }}
          className="w-20 h-20 rounded-full bg-emerald-500/20 dark:bg-emerald-500/30 flex items-center justify-center text-emerald-600 dark:text-emerald-400"
        >
          <CheckCircle2 size={40} strokeWidth={2} />
        </motion.div>
        <p className="text-gray-500 dark:text-gray-400 max-w-sm leading-relaxed">
          Admins get the full claims queue and fraud tools. Policy holders get their policies and a simple way to file claims.
        </p>
      </div>
    ),
  },
];

export function OnboardingPage({ onContinue, onBack, isDarkMode }: OnboardingPageProps) {
  const [step, setStep] = useState(0);
  const isLast = step === steps.length - 1;

  const handleNext = () => {
    if (isLast) onContinue();
    else setStep((s) => s + 1);
  };

  const handleBack = () => {
    if (step === 0) onBack();
    else setStep((s) => s - 1);
  };

  const current = steps[step];

  return (
    <div
      className={cn(
        'h-screen w-full flex flex-col items-center justify-center overflow-hidden relative font-sans transition-colors duration-500',
        'bg-[#FAFBFC] dark:bg-[#030712] text-gray-900 dark:text-white'
      )}
    >
      {/* Background */}
      <div className="absolute inset-0 pointer-events-none">
        <div className="absolute top-[-20%] left-[-10%] w-[70%] h-[70%] bg-orange-400/15 dark:bg-orange-500/10 rounded-full blur-[120px] animate-float" />
        <div className="absolute bottom-[-20%] right-[-10%] w-[70%] h-[70%] bg-blue-400/15 dark:bg-blue-600/10 rounded-full blur-[120px] animate-float" style={{ animationDelay: '2s' }} />
      </div>

      <div className="relative z-10 w-full max-w-2xl px-6 flex flex-col items-center">
        {/* Logo */}
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-10"
        >
          <VantageLogo size={56} />
        </motion.div>

        {/* Progress */}
        <div className="flex gap-2 mb-10">
          {steps.map((_, i) => (
            <motion.div
              key={i}
              initial={{ opacity: 0.5 }}
              animate={{ opacity: 1 }}
              className={cn(
                'h-1.5 rounded-full transition-all duration-300',
                i <= step ? 'w-8 bg-orange-500' : 'w-8 bg-gray-200 dark:bg-white/20'
              )}
            />
          ))}
        </div>

        {/* Step content */}
        <AnimatePresence mode="wait">
          <motion.div
            key={step}
            initial={{ opacity: 0, x: 24 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -24 }}
            transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
            className="w-full text-center"
          >
            <h1 className="text-2xl sm:text-3xl font-bold text-gray-900 dark:text-white mb-2">
              {current.title}
            </h1>
            <p className="text-gray-500 dark:text-gray-400 mb-10">
              {current.subtitle}
            </p>
            <div className="mb-12 min-h-[200px] flex flex-col items-center justify-center">
              {current.content}
            </div>
          </motion.div>
        </AnimatePresence>

        {/* Actions */}
        <div className="flex items-center justify-center gap-4 w-full">
          <motion.button
            type="button"
            onClick={handleBack}
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            className={cn(
              'inline-flex items-center gap-2 px-6 py-3 rounded-xl font-medium',
              'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white',
              'border border-gray-200 dark:border-white/10 hover:bg-white/50 dark:hover:bg-white/5'
            )}
          >
            <ArrowLeft size={20} />
            {step === 0 ? 'Back to home' : 'Back'}
          </motion.button>

          <motion.button
            type="button"
            onClick={handleNext}
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            className={cn(
              'inline-flex items-center gap-2 px-8 py-3 rounded-xl font-semibold',
              'bg-gradient-to-r from-orange-500 to-orange-600 hover:from-orange-400 hover:to-orange-500',
              'text-white shadow-lg shadow-orange-500/25'
            )}
          >
            {isLast ? 'Continue to sign in' : 'Next'}
            <ArrowRight size={20} />
          </motion.button>
        </div>
      </div>
    </div>
  );
}
