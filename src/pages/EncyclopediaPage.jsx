import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import { ArrowLeft, BookOpen, Search, ChevronRight, FileText, Loader2, X, Hash, Scale, Gavel, Building2, Users, Heart, Home, Landmark, Wifi, ShoppingCart, Leaf, Car } from 'lucide-react'
import API_BASE_URL from '../api_config'

const CATEGORY_ICONS = {
    "1. Criminal Laws": Gavel,
    "2. Civil Laws": Scale,
    "3. Constitutional & Administrative Laws": Building2,
    "4. Corporate & Business Laws": Landmark,
    "5. Labour & Employment Laws": Users,
    "6. Family Laws": Heart,
    "7. Property & Land Laws": Home,
    "8. Banking & Finance Laws": Landmark,
    "9. Cyber & Technology Laws": Wifi,
    "10. Consumer & Public Laws": ShoppingCart,
    "11. Environmental Laws": Leaf,
    "12. Motor & Transport Laws": Car,
}

const CATEGORY_COLORS = {
    "1. Criminal Laws": "from-red-500/15 to-red-600/5 border-red-500/25 hover:border-red-400/40",
    "2. Civil Laws": "from-blue-500/15 to-blue-600/5 border-blue-500/25 hover:border-blue-400/40",
    "3. Constitutional & Administrative Laws": "from-amber-500/15 to-amber-600/5 border-amber-500/25 hover:border-amber-400/40",
    "4. Corporate & Business Laws": "from-emerald-500/15 to-emerald-600/5 border-emerald-500/25 hover:border-emerald-400/40",
    "5. Labour & Employment Laws": "from-violet-500/15 to-violet-600/5 border-violet-500/25 hover:border-violet-400/40",
    "6. Family Laws": "from-pink-500/15 to-pink-600/5 border-pink-500/25 hover:border-pink-400/40",
    "7. Property & Land Laws": "from-sky-500/15 to-sky-600/5 border-sky-500/25 hover:border-sky-400/40",
    "8. Banking & Finance Laws": "from-teal-500/15 to-teal-600/5 border-teal-500/25 hover:border-teal-400/40",
    "9. Cyber & Technology Laws": "from-cyan-500/15 to-cyan-600/5 border-cyan-500/25 hover:border-cyan-400/40",
    "10. Consumer & Public Laws": "from-orange-500/15 to-orange-600/5 border-orange-500/25 hover:border-orange-400/40",
    "11. Environmental Laws": "from-lime-500/15 to-lime-600/5 border-lime-500/25 hover:border-lime-400/40",
    "12. Motor & Transport Laws": "from-slate-500/15 to-slate-600/5 border-slate-500/25 hover:border-slate-400/40",
}

const CATEGORY_ICON_COLORS = {
    "1. Criminal Laws": "text-red-400",
    "2. Civil Laws": "text-blue-400",
    "3. Constitutional & Administrative Laws": "text-amber-400",
    "4. Corporate & Business Laws": "text-emerald-400",
    "5. Labour & Employment Laws": "text-violet-400",
    "6. Family Laws": "text-pink-400",
    "7. Property & Land Laws": "text-sky-400",
    "8. Banking & Finance Laws": "text-teal-400",
    "9. Cyber & Technology Laws": "text-cyan-400",
    "10. Consumer & Public Laws": "text-orange-400",
    "11. Environmental Laws": "text-lime-400",
    "12. Motor & Transport Laws": "text-slate-400",
}

export default function EncyclopediaPage() {
    const navigate = useNavigate()
    const [categories, setCategories] = useState([])
    const [totalSections, setTotalSections] = useState(0)
    const [loading, setLoading] = useState(true)
    const [searchFilter, setSearchFilter] = useState('')

    // Detail view state
    const [selectedAct, setSelectedAct] = useState(null)
    const [actSections, setActSections] = useState([])
    const [loadingSections, setLoadingSections] = useState(false)
    const [sectionSearch, setSectionSearch] = useState('')

    useEffect(() => {
        fetchEncyclopedia()
    }, [])

    const fetchEncyclopedia = async () => {
        try {
            const token = localStorage.getItem("token") || ""
            const res = await fetch(`${API_BASE_URL}/encyclopedia`, {
                headers: { "Authorization": `Bearer ${token}` }
            })
            if (res.status === 401) { navigate('/login'); return; }
            const data = await res.json()
            setCategories(data.categories || [])
            setTotalSections(data.total_sections || 0)
        } catch (e) {
            console.error("Failed to load encyclopedia:", e)
        } finally {
            setLoading(false)
        }
    }

    const openAct = async (actCode) => {
        setSelectedAct(actCode)
        setLoadingSections(true)
        setSectionSearch('')
        try {
            const token = localStorage.getItem("token") || ""
            const res = await fetch(`${API_BASE_URL}/encyclopedia/${actCode}`, {
                headers: { "Authorization": `Bearer ${token}` }
            })
            if (res.status === 401) { navigate('/login'); return; }
            const data = await res.json()
            setActSections(data.sections || [])
        } catch (e) {
            console.error("Failed to load act sections:", e)
        } finally {
            setLoadingSections(false)
        }
    }

    const filteredCategories = categories.filter(cat => {
        if (!searchFilter) return true
        const q = searchFilter.toLowerCase()
        return cat.category.toLowerCase().includes(q) ||
            cat.acts.some(a => a.code.toLowerCase().includes(q) || a.name.toLowerCase().includes(q))
    })

    const filteredSections = actSections.filter(s => {
        if (!sectionSearch) return true
        const q = sectionSearch.toLowerCase()
        return s.number?.toLowerCase().includes(q) ||
            s.title?.toLowerCase().includes(q) ||
            s.text?.toLowerCase().includes(q)
    })

    if (loading) {
        return (
            <div className="min-h-screen bg-theme-main flex items-center justify-center">
                <Loader2 size={32} className="text-indigo-400 animate-spin" />
            </div>
        )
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
                        onClick={() => selectedAct ? setSelectedAct(null) : navigate('/chat')}
                        className="flex items-center gap-2 text-theme-muted hover:text-theme-primary transition-colors group"
                    >
                        <ArrowLeft size={18} className="group-hover:-translate-x-1 transition-transform" />
                        <span className="text-sm font-medium">{selectedAct ? 'Back to Encyclopedia' : 'Back to Chat'}</span>
                    </button>
                    <div className="w-px h-6 bg-theme-border/50" />
                    <div className="flex items-center gap-2.5">
                        <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-emerald-500 to-teal-600 flex items-center justify-center shadow-lg shadow-emerald-500/20">
                            <BookOpen size={16} className="text-white" />
                        </div>
                        <div>
                            <h1 className="text-[15px] font-bold">Legal Encyclopedia</h1>
                            <p className="text-[11px] text-theme-muted -mt-0.5">{totalSections.toLocaleString()} Sections • {categories.length} Categories</p>
                        </div>
                    </div>
                </div>
            </header>

            <AnimatePresence mode="wait">
                {!selectedAct ? (
                    /* ============ CATEGORY GRID VIEW ============ */
                    <motion.div
                        key="grid"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0, x: -50 }}
                        className="max-w-6xl mx-auto px-6 py-8"
                    >
                        {/* Title */}
                        <motion.div initial={{ y: 20, opacity: 0 }} animate={{ y: 0, opacity: 1 }} className="text-center mb-8">
                            <h2 className="text-3xl md:text-4xl font-bold bg-gradient-to-r from-emerald-400 via-teal-400 to-cyan-400 bg-clip-text text-transparent mb-3">
                                Indian Legal Encyclopedia
                            </h2>
                            <p className="text-theme-muted text-[15px]">
                                Browse {totalSections.toLocaleString()} sections across {categories.reduce((acc, c) => acc + c.acts.length, 0)} Acts of Indian Law
                            </p>
                        </motion.div>

                        {/* Search */}
                        <div className="max-w-lg mx-auto mb-10 relative">
                            <Search size={18} className="absolute left-4 top-1/2 -translate-y-1/2 text-theme-muted" />
                            <input
                                value={searchFilter}
                                onChange={(e) => setSearchFilter(e.target.value)}
                                placeholder="Search acts, categories..."
                                className="w-full pl-11 pr-4 py-3.5 bg-theme-input border border-theme-border/50 rounded-xl text-[14px] text-theme-primary placeholder:text-theme-muted/50 focus:outline-none focus:ring-2 focus:ring-emerald-500/30 focus:border-emerald-500/40 transition-all"
                            />
                            {searchFilter && (
                                <button onClick={() => setSearchFilter('')} className="absolute right-3 top-1/2 -translate-y-1/2 text-theme-muted hover:text-theme-primary">
                                    <X size={16} />
                                </button>
                            )}
                        </div>

                        {/* Categories Grid */}
                        <div className="space-y-6">
                            {filteredCategories.map((cat, catIdx) => {
                                const IconComponent = CATEGORY_ICONS[cat.category] || BookOpen
                                const colorClass = CATEGORY_COLORS[cat.category] || "from-gray-500/15 to-gray-600/5 border-gray-500/25"
                                const iconColor = CATEGORY_ICON_COLORS[cat.category] || "text-gray-400"

                                return (
                                    <motion.div
                                        key={cat.category}
                                        initial={{ y: 20, opacity: 0 }}
                                        animate={{ y: 0, opacity: 1 }}
                                        transition={{ delay: catIdx * 0.05 }}
                                    >
                                        <div className="flex items-center gap-3 mb-3">
                                            <IconComponent size={20} className={iconColor} />
                                            <h3 className="text-[16px] font-bold text-theme-primary">{cat.category}</h3>
                                            <span className="text-[11px] bg-theme-hover/60 px-2 py-0.5 rounded-full text-theme-muted font-medium">
                                                {cat.acts.length} acts
                                            </span>
                                        </div>
                                        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                                            {cat.acts.map((act, actIdx) => (
                                                <motion.button
                                                    key={act.code}
                                                    initial={{ scale: 0.95, opacity: 0 }}
                                                    animate={{ scale: 1, opacity: 1 }}
                                                    transition={{ delay: catIdx * 0.05 + actIdx * 0.03 }}
                                                    onClick={() => openAct(act.code)}
                                                    className={`group p-4 rounded-xl border bg-gradient-to-br ${colorClass} text-left transition-all hover:scale-[1.02] active:scale-[0.99] hover:shadow-lg`}
                                                >
                                                    <div className="flex items-start justify-between">
                                                        <div>
                                                            <div className="text-[14px] font-bold text-theme-primary group-hover:text-white/90 transition-colors">{act.name}</div>
                                                            <div className="text-[11px] text-theme-muted mt-0.5 font-mono">{act.code}</div>
                                                        </div>
                                                        <ChevronRight size={16} className="text-theme-muted group-hover:text-theme-primary group-hover:translate-x-1 transition-all mt-0.5" />
                                                    </div>
                                                    <div className="flex items-center gap-1.5 mt-3">
                                                        <Hash size={12} className="text-theme-muted" />
                                                        <span className="text-[12px] text-theme-muted font-medium">{act.section_count} sections</span>
                                                    </div>
                                                </motion.button>
                                            ))}
                                        </div>
                                    </motion.div>
                                )
                            })}
                        </div>
                    </motion.div>
                ) : (
                    /* ============ ACT DETAIL VIEW ============ */
                    <motion.div
                        key="detail"
                        initial={{ opacity: 0, x: 50 }}
                        animate={{ opacity: 1, x: 0 }}
                        exit={{ opacity: 0, x: 50 }}
                        className="max-w-4xl mx-auto px-6 py-8"
                    >
                        <div className="flex items-center justify-between mb-6">
                            <div>
                                <h2 className="text-2xl font-bold text-theme-primary">{selectedAct.replace(/_/g, ' ')}</h2>
                                <p className="text-theme-muted text-[13px] mt-0.5">{filteredSections.length} sections found</p>
                            </div>
                        </div>

                        {/* Section Search */}
                        <div className="relative mb-6">
                            <Search size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-theme-muted" />
                            <input
                                value={sectionSearch}
                                onChange={(e) => setSectionSearch(e.target.value)}
                                placeholder="Search sections by number, title, or text..."
                                className="w-full pl-10 pr-4 py-3 bg-theme-input border border-theme-border/50 rounded-xl text-[14px] text-theme-primary placeholder:text-theme-muted/50 focus:outline-none focus:ring-2 focus:ring-emerald-500/30 transition-all"
                            />
                        </div>

                        {loadingSections ? (
                            <div className="flex justify-center py-16">
                                <Loader2 size={28} className="text-emerald-400 animate-spin" />
                            </div>
                        ) : (
                            <div className="space-y-3">
                                {filteredSections.map((section, idx) => (
                                    <motion.details
                                        key={section.number}
                                        initial={{ opacity: 0, y: 10 }}
                                        animate={{ opacity: 1, y: 0 }}
                                        transition={{ delay: Math.min(idx * 0.02, 0.5) }}
                                        className="group bg-theme-hover/20 border border-theme-border/30 rounded-xl overflow-hidden hover:border-emerald-500/30 transition-colors"
                                    >
                                        <summary className="flex items-center gap-3 px-5 py-3.5 cursor-pointer select-none list-none hover:bg-theme-hover/40 transition-colors">
                                            <span className="px-2 py-0.5 bg-emerald-500/15 text-emerald-400 text-[11px] font-bold rounded-md font-mono shrink-0 min-w-[40px] text-center">
                                                §{section.number}
                                            </span>
                                            <span className="text-[14px] font-medium text-theme-primary truncate flex-1">
                                                {section.title || 'Untitled Section'}
                                            </span>
                                            <ChevronRight size={14} className="text-theme-muted group-open:rotate-90 transition-transform shrink-0" />
                                        </summary>
                                        <div className="px-5 pb-4 pt-2 border-t border-theme-border/20">
                                            <div className="text-[13px] leading-relaxed text-theme-primary/85 whitespace-pre-wrap font-mono bg-theme-main/50 rounded-lg p-4 border border-theme-border/15 max-h-96 overflow-y-auto custom-scrollbar">
                                                {section.text || 'No text available.'}
                                            </div>
                                        </div>
                                    </motion.details>
                                ))}
                            </div>
                        )}
                    </motion.div>
                )}
            </AnimatePresence>
        </motion.div>
    )
}
