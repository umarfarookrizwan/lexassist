import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import { ArrowLeft, ArrowLeftRight, Search, AlertCircle, BookOpen, Loader2, Scale, ChevronDown } from 'lucide-react'
import API_BASE_URL from '../api_config'

const COMPARISON_PAIRS = [
    { old_code: "IPC", new_code: "BNS", old_name: "Indian Penal Code, 1860", new_name: "Bharatiya Nyaya Sanhita, 2023", emoji: "⚔️", color: "from-red-500/20 to-orange-500/20", border: "border-red-500/30" },
    { old_code: "CRPC", new_code: "BNSS", old_name: "Code of Criminal Procedure, 1973", new_name: "Bharatiya Nagarik Suraksha Sanhita, 2023", emoji: "🛡️", color: "from-blue-500/20 to-cyan-500/20", border: "border-blue-500/30" },
    { old_code: "EVIDENCE", new_code: "BSA", old_name: "Indian Evidence Act, 1872", new_name: "Bharatiya Sakshya Adhiniyam, 2023", emoji: "📜", color: "from-amber-500/20 to-yellow-500/20", border: "border-amber-500/30" },
]

export default function LawComparePage() {
    const navigate = useNavigate()
    const [selectedPair, setSelectedPair] = useState(COMPARISON_PAIRS[0])
    const [sectionNumber, setSectionNumber] = useState('')
    const [result, setResult] = useState(null)
    const [loading, setLoading] = useState(false)
    const [error, setError] = useState(null)
    const [showDropdown, setShowDropdown] = useState(false)

    const handleCompare = async () => {
        if (!sectionNumber.trim()) return
        setLoading(true)
        setError(null)
        setResult(null)

        try {
            const token = localStorage.getItem("token") || ""
            const res = await fetch(`${API_BASE_URL}/compare`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}`
                },
                body: JSON.stringify({
                    old_act: selectedPair.old_code,
                    new_act: selectedPair.new_code,
                    section_number: sectionNumber.trim()
                })
            })

            if (res.status === 401) {
                navigate('/login')
                return
            }

            const data = await res.json()
            setResult(data)
        } catch (e) {
            setError("Failed to fetch comparison. Ensure the backend is running.")
        } finally {
            setLoading(false)
        }
    }

    const handleKeyDown = (e) => {
        if (e.key === 'Enter') handleCompare()
    }

    return (
        <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="min-h-screen bg-theme-main text-theme-primary transition-colors duration-300"
        >
            {/* Header */}
            <header className="h-16 border-b border-theme-border/30 flex items-center justify-between px-6 bg-theme-sidebar/50 backdrop-blur-sm sticky top-0 z-30">
                <div className="flex items-center gap-4">
                    <button
                        onClick={() => navigate('/chat')}
                        className="flex items-center gap-2 text-theme-muted hover:text-theme-primary transition-colors group"
                    >
                        <ArrowLeft size={18} className="group-hover:-translate-x-1 transition-transform" />
                        <span className="text-sm font-medium">Back to Chat</span>
                    </button>
                    <div className="w-px h-6 bg-theme-border/50" />
                    <div className="flex items-center gap-2.5">
                        <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center shadow-lg shadow-indigo-500/20">
                            <ArrowLeftRight size={16} className="text-white" />
                        </div>
                        <div>
                            <h1 className="text-[15px] font-bold">Law Comparison Tool</h1>
                            <p className="text-[11px] text-theme-muted -mt-0.5">Old Laws ↔ New Laws Side-by-Side</p>
                        </div>
                    </div>
                </div>
            </header>

            <div className="max-w-6xl mx-auto px-6 py-8">
                {/* Hero Section */}
                <motion.div
                    initial={{ y: 20, opacity: 0 }}
                    animate={{ y: 0, opacity: 1 }}
                    transition={{ delay: 0.1 }}
                    className="text-center mb-10"
                >
                    <h2 className="text-3xl md:text-4xl font-bold bg-gradient-to-r from-indigo-400 via-purple-400 to-pink-400 bg-clip-text text-transparent mb-3">
                        Compare Old & New Indian Laws
                    </h2>
                    <p className="text-theme-muted text-[15px] max-w-2xl mx-auto">
                        India replaced its colonial-era criminal laws in 2023. Compare any section side-by-side to understand what changed.
                    </p>
                </motion.div>

                {/* Search Controls */}
                <motion.div
                    initial={{ y: 20, opacity: 0 }}
                    animate={{ y: 0, opacity: 1 }}
                    transition={{ delay: 0.2 }}
                    className="bg-theme-sidebar/50 border border-theme-border/40 rounded-2xl p-6 mb-8 backdrop-blur-sm"
                >
                    <div className="flex flex-col md:flex-row gap-4 items-end">
                        {/* Law Pair Selector */}
                        <div className="flex-1 w-full relative">
                            <label className="text-xs font-semibold text-theme-muted uppercase tracking-wider mb-2 block">Select Law Pair</label>
                            <button
                                onClick={() => setShowDropdown(!showDropdown)}
                                className="w-full flex items-center justify-between px-4 py-3 bg-theme-input border border-theme-border/60 rounded-xl text-[14px] font-medium text-theme-primary hover:border-indigo-500/50 transition-colors"
                            >
                                <span className="flex items-center gap-2.5">
                                    <span className="text-lg">{selectedPair.emoji}</span>
                                    <span>{selectedPair.old_code} ↔ {selectedPair.new_code}</span>
                                </span>
                                <ChevronDown size={16} className={`text-theme-muted transition-transform ${showDropdown ? 'rotate-180' : ''}`} />
                            </button>
                            <AnimatePresence>
                                {showDropdown && (
                                    <motion.div
                                        initial={{ opacity: 0, y: -5, scale: 0.97 }}
                                        animate={{ opacity: 1, y: 0, scale: 1 }}
                                        exit={{ opacity: 0, y: -5, scale: 0.97 }}
                                        className="absolute top-full left-0 right-0 mt-2 bg-theme-sidebar border border-theme-border/60 rounded-xl shadow-2xl shadow-black/30 z-20 overflow-hidden"
                                    >
                                        {COMPARISON_PAIRS.map((pair) => (
                                            <button
                                                key={pair.old_code}
                                                onClick={() => { setSelectedPair(pair); setShowDropdown(false); }}
                                                className={`w-full flex items-center gap-3 px-4 py-3.5 text-left hover:bg-theme-hover transition-colors border-b border-theme-border/20 last:border-0 ${selectedPair.old_code === pair.old_code ? 'bg-indigo-500/10' : ''}`}
                                            >
                                                <span className="text-xl">{pair.emoji}</span>
                                                <div>
                                                    <div className="text-[13px] font-semibold text-theme-primary">{pair.old_name} → {pair.new_name}</div>
                                                    <div className="text-[11px] text-theme-muted">{pair.old_code} ↔ {pair.new_code}</div>
                                                </div>
                                            </button>
                                        ))}
                                    </motion.div>
                                )}
                            </AnimatePresence>
                        </div>

                        {/* Section Number Input */}
                        <div className="w-full md:w-48">
                            <label className="text-xs font-semibold text-theme-muted uppercase tracking-wider mb-2 block">Section Number</label>
                            <input
                                type="text"
                                value={sectionNumber}
                                onChange={(e) => setSectionNumber(e.target.value)}
                                onKeyDown={handleKeyDown}
                                placeholder="e.g., 302"
                                className="w-full px-4 py-3 bg-theme-input border border-theme-border/60 rounded-xl text-[14px] font-medium text-theme-primary placeholder:text-theme-muted/50 focus:outline-none focus:ring-2 focus:ring-indigo-500/40 focus:border-indigo-500/50 transition-all"
                            />
                        </div>

                        {/* Compare Button */}
                        <button
                            onClick={handleCompare}
                            disabled={!sectionNumber.trim() || loading}
                            className="flex items-center gap-2.5 px-6 py-3 bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-500 hover:to-purple-500 text-white rounded-xl font-semibold text-[14px] shadow-lg shadow-indigo-500/25 disabled:opacity-40 disabled:cursor-not-allowed transition-all hover:shadow-xl hover:shadow-indigo-500/30 hover:-translate-y-0.5 active:translate-y-0 whitespace-nowrap"
                        >
                            {loading ? (
                                <Loader2 size={18} className="animate-spin" />
                            ) : (
                                <Search size={18} />
                            )}
                            Compare
                        </button>
                    </div>
                </motion.div>

                {/* Error */}
                {error && (
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        className="flex items-center gap-3 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-[14px] mb-6"
                    >
                        <AlertCircle size={18} />
                        {error}
                    </motion.div>
                )}

                {/* Results */}
                <AnimatePresence mode="wait">
                    {result && (
                        <motion.div
                            key="result"
                            initial={{ opacity: 0, y: 30 }}
                            animate={{ opacity: 1, y: 0 }}
                            exit={{ opacity: 0, y: -20 }}
                            transition={{ duration: 0.4, type: "spring", stiffness: 200, damping: 25 }}
                        >
                            {/* Section Title Banner */}
                            <div className="flex items-center gap-3 mb-6">
                                <Scale size={20} className="text-indigo-400" />
                                <h3 className="text-lg font-bold">
                                    Section {sectionNumber} — Side by Side Comparison
                                </h3>
                            </div>

                            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                                {/* Old Law Panel */}
                                <motion.div
                                    initial={{ x: -30, opacity: 0 }}
                                    animate={{ x: 0, opacity: 1 }}
                                    transition={{ delay: 0.1 }}
                                    className="rounded-2xl border border-red-500/20 bg-gradient-to-b from-red-500/5 to-transparent overflow-hidden"
                                >
                                    <div className="px-5 py-4 border-b border-red-500/15 bg-red-500/5">
                                        <div className="flex items-center gap-2 mb-1">
                                            <span className="px-2 py-0.5 bg-red-500/20 text-red-400 text-[11px] font-bold rounded-md uppercase tracking-wider">Old Law</span>
                                            <span className="text-[11px] text-theme-muted">Repealed</span>
                                        </div>
                                        <h4 className="text-[15px] font-bold text-theme-primary">{result.old_act.name}</h4>
                                        {result.old_act.section_title && (
                                            <p className="text-[13px] text-theme-muted mt-0.5">Section {result.old_act.section_number} — {result.old_act.section_title}</p>
                                        )}
                                    </div>
                                    <div className="p-5">
                                        {result.old_act.found ? (
                                            <div className="text-[14px] leading-relaxed text-theme-primary/90 whitespace-pre-wrap font-mono bg-theme-hover/30 rounded-xl p-4 border border-theme-border/20 max-h-[500px] overflow-y-auto custom-scrollbar">
                                                {result.old_act.section_text}
                                            </div>
                                        ) : (
                                            <div className="flex flex-col items-center justify-center py-12 text-theme-muted">
                                                <AlertCircle size={32} className="mb-3 opacity-40" />
                                                <p className="text-[14px] font-medium">Section {sectionNumber} not found</p>
                                                <p className="text-[12px] mt-1">This section may not exist in {result.old_act.code}</p>
                                            </div>
                                        )}
                                    </div>
                                </motion.div>

                                {/* New Law Panel */}
                                <motion.div
                                    initial={{ x: 30, opacity: 0 }}
                                    animate={{ x: 0, opacity: 1 }}
                                    transition={{ delay: 0.2 }}
                                    className="rounded-2xl border border-green-500/20 bg-gradient-to-b from-green-500/5 to-transparent overflow-hidden"
                                >
                                    <div className="px-5 py-4 border-b border-green-500/15 bg-green-500/5">
                                        <div className="flex items-center gap-2 mb-1">
                                            <span className="px-2 py-0.5 bg-green-500/20 text-green-400 text-[11px] font-bold rounded-md uppercase tracking-wider">New Law</span>
                                            <span className="text-[11px] text-theme-muted">In Effect</span>
                                        </div>
                                        <h4 className="text-[15px] font-bold text-theme-primary">{result.new_act.name}</h4>
                                        {result.new_act.section_title && (
                                            <p className="text-[13px] text-theme-muted mt-0.5">Section {result.new_act.section_number} — {result.new_act.section_title}</p>
                                        )}
                                    </div>
                                    <div className="p-5">
                                        {result.new_act.found ? (
                                            <div className="text-[14px] leading-relaxed text-theme-primary/90 whitespace-pre-wrap font-mono bg-theme-hover/30 rounded-xl p-4 border border-theme-border/20 max-h-[500px] overflow-y-auto custom-scrollbar">
                                                {result.new_act.section_text}
                                            </div>
                                        ) : (
                                            <div className="flex flex-col items-center justify-center py-12 text-theme-muted">
                                                <AlertCircle size={32} className="mb-3 opacity-40" />
                                                <p className="text-[14px] font-medium">Section {sectionNumber} not found</p>
                                                <p className="text-[12px] mt-1">This section may not exist in {result.new_act.code}</p>
                                            </div>
                                        )}
                                    </div>
                                </motion.div>
                            </div>

                            {/* Quick Compare Suggestions */}
                            <div className="mt-8 pt-6 border-t border-theme-border/30">
                                <p className="text-xs font-semibold text-theme-muted uppercase tracking-wider mb-3">Try comparing these popular sections</p>
                                <div className="flex flex-wrap gap-2">
                                    {["302", "376", "420", "498A", "304", "307", "354", "379", "406", "34"].map(sec => (
                                        <button
                                            key={sec}
                                            onClick={() => { setSectionNumber(sec); }}
                                            className="px-3.5 py-1.5 bg-theme-hover/50 border border-theme-border/40 rounded-lg text-[13px] font-medium text-theme-primary hover:bg-indigo-500/15 hover:border-indigo-500/30 hover:text-indigo-400 transition-all"
                                        >
                                            § {sec}
                                        </button>
                                    ))}
                                </div>
                            </div>
                        </motion.div>
                    )}
                </AnimatePresence>

                {/* Empty State */}
                {!result && !loading && (
                    <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ delay: 0.3 }}
                        className="text-center py-16"
                    >
                        <div className="w-20 h-20 mx-auto rounded-2xl bg-gradient-to-br from-indigo-500/10 to-purple-500/10 border border-indigo-500/20 flex items-center justify-center mb-5">
                            <ArrowLeftRight size={36} className="text-indigo-400/60" />
                        </div>
                        <h3 className="text-lg font-semibold text-theme-primary mb-2">Enter a section number to compare</h3>
                        <p className="text-[14px] text-theme-muted max-w-md mx-auto">
                            Select a law pair above and type a section number to see the old and new legal text side by side.
                        </p>

                        {/* Feature Cards */}
                        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-10 max-w-3xl mx-auto">
                            {COMPARISON_PAIRS.map((pair, i) => (
                                <motion.div
                                    key={pair.old_code}
                                    initial={{ y: 20, opacity: 0 }}
                                    animate={{ y: 0, opacity: 1 }}
                                    transition={{ delay: 0.4 + i * 0.1 }}
                                    onClick={() => setSelectedPair(pair)}
                                    className={`p-5 rounded-2xl border ${pair.border} bg-gradient-to-br ${pair.color} cursor-pointer hover:scale-[1.03] transition-all group`}
                                >
                                    <span className="text-3xl block mb-3">{pair.emoji}</span>
                                    <h4 className="text-[13px] font-bold text-theme-primary mb-1">{pair.old_code} → {pair.new_code}</h4>
                                    <p className="text-[11px] text-theme-muted leading-relaxed">{pair.old_name} replaced by {pair.new_name}</p>
                                </motion.div>
                            ))}
                        </div>
                    </motion.div>
                )}
            </div>
        </motion.div>
    )
}
