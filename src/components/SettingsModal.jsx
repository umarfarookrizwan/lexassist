import { motion, AnimatePresence } from 'framer-motion'
import { X, Briefcase, Gavel, FileText, Bot } from 'lucide-react'

export default function SettingsModal({ isOpen, onClose, aiPersona, setAiPersona }) {
    const personas = [
        {
            id: 'Helpful Paralegal',
            icon: <Briefcase size={20} className="text-blue-500" />,
            title: 'Helpful Paralegal',
            description: 'Friendly, explanatory, and thorough. Breaks down complex legal jargon into easy-to-understand concepts.'
        },
        {
            id: 'Snarky Judge',
            icon: <Gavel size={20} className="text-red-500" />,
            title: 'Snarky Judge',
            description: 'Direct, critical, and authoritative. Points out flaws in arguments and demands precise legal reasoning.'
        },
        {
            id: 'Contract Drafter',
            icon: <FileText size={20} className="text-green-500" />,
            title: 'Contract Drafter',
            description: 'Hyper-focused on precise language, loopholes, and standard boilerplate clauses. Very formal.'
        },
        {
            id: 'Neutral AI',
            icon: <Bot size={20} className="text-purple-500" />,
            title: 'Neutral AI',
            description: 'Objective, concise, and emotionless delivery of facts and case laws without any stylistic flair.'
        }
    ]

    return (
        <AnimatePresence>
            {isOpen && (
                <>
                    {/* Backdrop */}
                    <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        transition={{ duration: 0.2 }}
                        onClick={onClose}
                        className="fixed inset-0 bg-black/60 backdrop-blur-sm z-40"
                    />

                    {/* Modal */}
                    <motion.div
                        initial={{ opacity: 0, scale: 0.95, y: 20 }}
                        animate={{ opacity: 1, scale: 1, y: 0 }}
                        exit={{ opacity: 0, scale: 0.95, y: 20 }}
                        transition={{ duration: 0.2, type: 'spring', damping: 25, stiffness: 300 }}
                        className="fixed top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-full max-w-md bg-theme-sidebar border border-theme-border/60 shadow-2xl rounded-2xl z-50 overflow-hidden flex flex-col"
                    >
                        <div className="flex items-center justify-between p-4 border-b border-theme-border/40">
                            <h2 className="text-lg font-semibold text-theme-primary">Chat Settings</h2>
                            <button
                                onClick={onClose}
                                className="p-1.5 rounded-lg text-theme-muted hover:text-theme-primary hover:bg-theme-hover transition-colors"
                            >
                                <X size={20} />
                            </button>
                        </div>

                        <div className="p-5 flex-1 overflow-y-auto">
                            <div className="mb-4">
                                <h3 className="text-sm font-semibold text-theme-primary mb-1">AI Persona / System Prompt</h3>
                                <p className="text-xs text-theme-muted mb-4">Choose how LexAssist should respond to your queries.</p>

                                <div className="space-y-3">
                                    {personas.map(p => (
                                        <button
                                            key={p.id}
                                            onClick={() => {
                                                setAiPersona(p.id)
                                                // Automatically close or wait for explicit close? Let's just select
                                            }}
                                            className={`w-full flex items-start gap-3 p-3 rounded-xl border text-left transition-colors ${aiPersona === p.id
                                                    ? 'bg-blue-500/10 border-blue-500/50 outline outline-1 outline-blue-500/50'
                                                    : 'bg-theme-input border-theme-border/50 hover:border-theme-border hover:bg-theme-hover'
                                                }`}
                                        >
                                            <div className={`mt-0.5 p-1.5 rounded-lg shrink-0 ${aiPersona === p.id ? 'bg-blue-500/20' : 'bg-theme-hover'}`}>
                                                {p.icon}
                                            </div>
                                            <div>
                                                <div className="text-sm font-semibold text-theme-primary mb-0.5">{p.title}</div>
                                                <div className="text-xs text-theme-muted leading-relaxed">{p.description}</div>
                                            </div>
                                        </button>
                                    ))}
                                </div>
                            </div>
                        </div>

                        <div className="p-4 border-t border-theme-border/40 bg-theme-main/30 flex justify-end">
                            <button
                                onClick={onClose}
                                className="px-5 py-2 bg-theme-btn hover:bg-theme-btn-hover text-theme-inverted text-sm font-semibold rounded-lg shadow-sm transition-colors"
                            >
                                Apply Changes
                            </button>
                        </div>
                    </motion.div>
                </>
            )}
        </AnimatePresence>
    )
}
