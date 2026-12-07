import { AnimatePresence, motion } from 'framer-motion'

export const EASE_SMOOTH = [0.22, 1, 0.36, 1]

export function FadeInSection({ children, className = '', delay = 0 }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 18 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.12 }}
      transition={{ duration: 0.45, delay, ease: EASE_SMOOTH }}
      className={className}
    >
      {children}
    </motion.div>
  )
}

export function StaggerGrid({ children, className = '' }) {
  return (
    <motion.div
      initial="hidden"
      whileInView="visible"
      viewport={{ once: true, amount: 0.08 }}
      variants={{
        hidden: {},
        visible: {
          transition: {
            staggerChildren: 0.055,
          },
        },
      }}
      className={className}
    >
      {children}
    </motion.div>
  )
}

export function StaggerItem({ children, className = '' }) {
  return (
    <motion.div
      variants={{
        hidden: { opacity: 0, y: 16 },
        visible: {
          opacity: 1,
          y: 0,
          transition: { duration: 0.4, ease: EASE_SMOOTH },
        },
      }}
      className={className}
    >
      {children}
    </motion.div>
  )
}

export function AnimatedBanner({ show, children, className = '' }) {
  return (
    <AnimatePresence>
      {show && (
        <motion.div
          initial={{ opacity: 0, y: -8, scale: 0.99 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          exit={{ opacity: 0, y: -8, scale: 0.99 }}
          transition={{ duration: 0.25, ease: EASE_SMOOTH }}
          className={className}
        >
          {children}
        </motion.div>
      )}
    </AnimatePresence>
  )
}

export function EquipmentCardSkeleton() {
  return (
    <div className="agri-card overflow-hidden rounded-2xl animate-pulse">
      <div className="aspect-[4/3] w-full bg-[#DDE7D5]" />
      <div className="p-5 space-y-3">
        <div className="h-5 w-3/4 rounded bg-[#DDE7D5]" />
        <div className="h-4 w-1/2 rounded bg-[#F5F3E9]" />
        <div className="flex justify-between pt-2">
          <div className="h-5 w-1/3 rounded bg-[#DDE7D5]" />
          <div className="h-4 w-1/4 rounded bg-[#F5F3E9]" />
        </div>
        <div className="flex gap-2.5 pt-3 border-t border-[#F5F3E9]">
          <div className="h-11 flex-1 rounded-xl bg-[#F5F3E9]" />
          <div className="h-11 flex-1 rounded-xl bg-[#DDE7D5]" />
        </div>
      </div>
    </div>
  )
}

