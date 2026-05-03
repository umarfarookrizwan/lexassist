import { useState, useEffect, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import API_BASE_URL from '../api_config'
import {
    Search, Filter, ChevronLeft, ChevronRight, Calendar, User,
    Scale, BookOpen, X, Download, ArrowLeft, Loader2, Database,
    Gavel, FileText, AlertTriangle
} from 'lucide-react'

const API = API_BASE_URL

export default function CaseSearchPage() {
    const navigate = useNavigate()
    const [query, setQuery] = useState('')
    const [cases, setCases] = useState([])
    const [total, setTotal] = useState(0)
    const [page, setPage] = useState(0)
    const [loading, setLoading] = useState(false)
    const [selectedCase, setSelectedCase] = useState(null)
    const [showFilters, setShowFilters] = useState(false)

    // Filters
    const [filterSection, setFilterSection] = useState('')
    const [filterAct, setFilterAct] = useState('')
    const [filterJudge, setFilterJudge] = useState('')
    const [filterYear, setFilterYear] = useState('')
    const [filterCaseType, setFilterCaseType] = useState('')

    // Ingestion
    const [ingestionStatus, setIngestionStatus] = useState(null)
    const [ingesting, setIngesting] = useState(false)

    const LIMIT = 20

    const fetchCases = useCallback(async () => {
        setLoading(true)
        try {
            const token = localStorage.getItem('token') || ''
            const params = new URLSearchParams()
            if (query) params.set('q', query)
            if (filterSection) params.set('section', filterSection)
            if (filterAct) params.set('act', filterAct)
            if (filterJudge) params.set('judge', filterJudge)
            if (filterYear) params.set('year', filterYear)
            if (filterCaseType) params.set('case_type', filterCaseType)
            params.set('skip', page * LIMIT)
            params.set('limit', LIMIT)

            const res = await fetch(`${API}/search?${params}`, {
                headers: { Authorization: `Bearer ${token}` }
            })
            const data = await res.json()
            setCases(data.cases || [])
            setTotal(data.total || 0)
        } catch (e) {
            console.error('Failed to fetch cases:', e)
        }
        setLoading(false)
    }, [query, page, filterSection, filterAct, filterJudge, filterYear, filterCaseType])

    const fetchIngestionStatus = async () => {
        try {
            const token = localStorage.getItem('token') || ''
            const res = await fetch(`${API}/ingest/status`, {
                headers: { Authorization: `Bearer ${token}` }
            })
            const data = await res.json()
            setIngestionStatus(data)
        } catch { /* ignore */ }
    }

    const triggerIngestion = async () => {
        setIngesting(true)
        try {
            const token = localStorage.getItem('token') || ''
            await fetch(`${API}/ingest/sc`, {
                method: 'POST',
                headers: { Authorization: `Bearer ${token}` }
            })
            // Poll status
            const interval = setInterval(async () => {
                await fetchIngestionStatus()
            }, 5000)
            setTimeout(() => clearInterval(interval), 300000) // Stop after 5 min
        } catch (e) {
            console.error('Ingestion failed:', e)
        }
        setIngesting(false)
    }

    useEffect(() => { fetchCases() }, [fetchCases])
    useEffect(() => { fetchIngestionStatus() }, [])

    const handleSearch = (e) => {
        e.preventDefault()
        setPage(0)
        fetchCases()
    }

    const clearFilters = () => {
        setFilterSection('')
        setFilterAct('')
        setFilterJudge('')
        setFilterYear('')
        setFilterCaseType('')
        setPage(0)
    }

    const loadFullCase = async (caseId) => {
        try {
            const token = localStorage.getItem('token') || ''
            const res = await fetch(`${API}/cases/${caseId}`, {
                headers: { Authorization: `Bearer ${token}` }
            })
            const data = await res.json()
            setSelectedCase(data)
        } catch (e) {
            console.error('Failed to load case:', e)
        }
    }

    const totalPages = Math.ceil(total / LIMIT)
    const hasActiveFilters = filterSection || filterAct || filterJudge || filterYear || filterCaseType

    return (
        <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="min-h-screen bg-[#0a0a0f] text-white"
        >
            {/* Header */}
            <header className="sticky top-0 z-30 bg-[#0a0a0f]/95 backdrop-blur-xl border-b border-white/5">
                <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-3 flex items-center justify-between">
                    <div className="flex items-center gap-3">
                        <button
                            onClick={() => navigate('/chat')}
                            className="p-2 rounded-lg hover:bg-white/5 transition-colors text-white/60 hover:text-white"
                        >
                            <ArrowLeft size={20} />
                        </button>
                        <div className="flex items-center gap-2">
                            <Gavel size={20} className="text-amber-400" />
                            <h1 className="text-lg font-bold">Supreme Court Case Database</h1>
                        </div>
                        <span className="text-xs bg-amber-500/10 text-amber-400 px-2 py-0.5 rounded-full border border-amber-500/20 font-medium">
                            {total.toLocaleString()} cases
                        </span>
                    </div>

                    <div className="flex items-center gap-2">
                        {ingestionStatus && ingestionStatus.total_cases_in_db === 0 && (
                            <button
                                onClick={triggerIngestion}
                                disabled={ingesting}
                                className="flex items-center gap-2 px-4 py-2 bg-amber-500 hover:bg-amber-600 text-black font-semibold rounded-lg transition-colors text-sm disabled:opacity-50"
                            >
                                {ingesting ? <Loader2 size={16} className="animate-spin" /> : <Download size={16} />}
                                Download Dataset
                            </button>
                        )}
                        {ingestionStatus && ingestionStatus.total_cases_in_db > 0 && (
                            <div className="flex items-center gap-2 text-xs text-white/50">
                                <Database size={14} className="text-green-400" />
                                <span>{ingestionStatus.total_cases_in_db.toLocaleString()} cases loaded</span>
                                <span>•</span>
                                <span>{ingestionStatus.years_completed} years</span>
                            </div>
                        )}
                    </div>
                </div>
            </header>

            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
                {/* Search Bar */}
                <form onSubmit={handleSearch} className="relative mb-6">
                    <div className="flex gap-2">
                        <div className="flex-1 relative">
                            <Search size={18} className="absolute left-4 top-1/2 -translate-y-1/2 text-white/30" />
                            <input
                                type="text"
                                value={query}
                                onChange={(e) => setQuery(e.target.value)}
                                placeholder="Search cases by title, petitioner, respondent, citation..."
                                className="w-full bg-white/5 border border-white/10 rounded-xl pl-12 pr-4 py-3.5 text-white placeholder:text-white/25 focus:outline-none focus:border-amber-500/50 focus:ring-1 focus:ring-amber-500/20 transition-all text-sm"
                                id="case-search-input"
                            />
                        </div>
                        <button
                            type="button"
                            onClick={() => setShowFilters(!showFilters)}
                            className={`px-4 py-3 rounded-xl border transition-colors flex items-center gap-2 text-sm font-medium ${
                                hasActiveFilters
                                    ? 'bg-amber-500/10 border-amber-500/30 text-amber-400'
                                    : 'bg-white/5 border-white/10 text-white/60 hover:text-white hover:bg-white/10'
                            }`}
                        >
                            <Filter size={16} />
                            Filters
                            {hasActiveFilters && (
                                <span className="w-2 h-2 rounded-full bg-amber-400" />
                            )}
                        </button>
                        <button
                            type="submit"
                            className="px-6 py-3 bg-amber-500 hover:bg-amber-600 text-black font-semibold rounded-xl transition-colors text-sm"
                        >
                            Search
                        </button>
                    </div>
                </form>

                {/* Filters Panel */}
                <AnimatePresence>
                    {showFilters && (
                        <motion.div
                            initial={{ height: 0, opacity: 0 }}
                            animate={{ height: 'auto', opacity: 1 }}
                            exit={{ height: 0, opacity: 0 }}
                            transition={{ duration: 0.2 }}
                            className="overflow-hidden mb-6"
                        >
                            <div className="bg-white/[0.03] border border-white/10 rounded-xl p-4">
                                <div className="flex items-center justify-between mb-3">
                                    <h3 className="text-sm font-semibold text-white/80 flex items-center gap-2">
                                        <Filter size={14} /> Advanced Filters
                                    </h3>
                                    {hasActiveFilters && (
                                        <button
                                            onClick={clearFilters}
                                            className="text-xs text-amber-400 hover:text-amber-300 flex items-center gap-1"
                                        >
                                            <X size={12} /> Clear all
                                        </button>
                                    )}
                                </div>
                                <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-5 gap-3">
                                    <div>
                                        <label className="text-xs text-white/40 mb-1 block">Section</label>
                                        <input
                                            type="text"
                                            value={filterSection}
                                            onChange={(e) => setFilterSection(e.target.value)}
                                            placeholder="e.g., 302"
                                            className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm text-white placeholder:text-white/20 focus:outline-none focus:border-amber-500/50"
                                        />
                                    </div>
                                    <div>
                                        <label className="text-xs text-white/40 mb-1 block">Act</label>
                                        <input
                                            type="text"
                                            value={filterAct}
                                            onChange={(e) => setFilterAct(e.target.value)}
                                            placeholder="e.g., IPC"
                                            className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm text-white placeholder:text-white/20 focus:outline-none focus:border-amber-500/50"
                                        />
                                    </div>
                                    <div>
                                        <label className="text-xs text-white/40 mb-1 block">Judge</label>
                                        <input
                                            type="text"
                                            value={filterJudge}
                                            onChange={(e) => setFilterJudge(e.target.value)}
                                            placeholder="Judge name"
                                            className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm text-white placeholder:text-white/20 focus:outline-none focus:border-amber-500/50"
                                        />
                                    </div>
                                    <div>
                                        <label className="text-xs text-white/40 mb-1 block">Year</label>
                                        <input
                                            type="number"
                                            value={filterYear}
                                            onChange={(e) => setFilterYear(e.target.value)}
                                            placeholder="e.g., 2024"
                                            min="1950"
                                            max="2025"
                                            className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm text-white placeholder:text-white/20 focus:outline-none focus:border-amber-500/50"
                                        />
                                    </div>
                                    <div>
                                        <label className="text-xs text-white/40 mb-1 block">Case Type</label>
                                        <select
                                            value={filterCaseType}
                                            onChange={(e) => setFilterCaseType(e.target.value)}
                                            className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-amber-500/50"
                                        >
                                            <option value="" className="bg-[#1a1a2e]">All Types</option>
                                            <option value="Criminal Appeal" className="bg-[#1a1a2e]">Criminal Appeal</option>
                                            <option value="Civil Appeal" className="bg-[#1a1a2e]">Civil Appeal</option>
                                            <option value="Writ Petition" className="bg-[#1a1a2e]">Writ Petition</option>
                                            <option value="Special Leave Petition" className="bg-[#1a1a2e]">SLP</option>
                                            <option value="Transfer Petition" className="bg-[#1a1a2e]">Transfer Petition</option>
                                            <option value="Review Petition" className="bg-[#1a1a2e]">Review Petition</option>
                                            <option value="Contempt Petition" className="bg-[#1a1a2e]">Contempt</option>
                                            <option value="Appeal" className="bg-[#1a1a2e]">Appeal</option>
                                            <option value="Other" className="bg-[#1a1a2e]">Other</option>
                                        </select>
                                    </div>
                                </div>
                            </div>
                        </motion.div>
                    )}
                </AnimatePresence>

                {/* No Data State */}
                {!loading && total === 0 && !query && !hasActiveFilters && (
                    <motion.div
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        className="text-center py-20"
                    >
                        <div className="w-20 h-20 mx-auto mb-6 rounded-2xl bg-amber-500/10 border border-amber-500/20 flex items-center justify-center">
                            <Database size={36} className="text-amber-400" />
                        </div>
                        <h2 className="text-2xl font-bold mb-3">Supreme Court Dataset</h2>
                        <p className="text-white/50 mb-8 max-w-md mx-auto">
                            Download 35,000+ Supreme Court judgments (1950-2025) from the AWS Open Data Registry. 
                            No authentication required.
                        </p>
                        <button
                            onClick={triggerIngestion}
                            disabled={ingesting}
                            className="px-8 py-3 bg-gradient-to-r from-amber-500 to-orange-500 hover:from-amber-600 hover:to-orange-600 text-black font-bold rounded-xl transition-all text-base shadow-lg shadow-amber-500/20 disabled:opacity-50 flex items-center gap-2 mx-auto"
                        >
                            {ingesting ? <Loader2 size={20} className="animate-spin" /> : <Download size={20} />}
                            Download All Case Data (1950-2025)
                        </button>
                        <p className="text-xs text-white/30 mt-4">
                            Data source: s3://indian-supreme-court-judgments/ • CC-BY-4.0 License
                        </p>

                        {/* Ingestion Progress */}
                        {ingestionStatus && ingestionStatus.years_in_progress > 0 && (
                            <div className="mt-8 max-w-md mx-auto">
                                <div className="bg-white/5 border border-white/10 rounded-xl p-4">
                                    <div className="flex items-center gap-2 mb-2">
                                        <Loader2 size={16} className="animate-spin text-amber-400" />
                                        <span className="text-sm font-medium">Downloading...</span>
                                    </div>
                                    <div className="text-xs text-white/50">
                                        {ingestionStatus.years_completed} years done • {ingestionStatus.total_cases_in_db} cases loaded
                                    </div>
                                    <div className="w-full bg-white/10 rounded-full h-1.5 mt-2">
                                        <div
                                            className="bg-amber-400 h-1.5 rounded-full transition-all"
                                            style={{ width: `${(ingestionStatus.years_completed / 76) * 100}%` }}
                                        />
                                    </div>
                                </div>
                            </div>
                        )}
                    </motion.div>
                )}

                {/* Results Grid */}
                {(total > 0 || query || hasActiveFilters) && (
                    <>
                        <div className="flex items-center justify-between mb-4">
                            <p className="text-sm text-white/50">
                                {loading ? 'Searching...' : `${total.toLocaleString()} results found`}
                                {query && <span> for "<span className="text-amber-400">{query}</span>"</span>}
                            </p>
                            {totalPages > 1 && (
                                <div className="flex items-center gap-2 text-sm">
                                    <button
                                        onClick={() => setPage(p => Math.max(0, p - 1))}
                                        disabled={page === 0}
                                        className="p-1.5 rounded-lg hover:bg-white/10 disabled:opacity-20 transition-colors"
                                    >
                                        <ChevronLeft size={16} />
                                    </button>
                                    <span className="text-white/50">
                                        Page {page + 1} of {totalPages}
                                    </span>
                                    <button
                                        onClick={() => setPage(p => Math.min(totalPages - 1, p + 1))}
                                        disabled={page >= totalPages - 1}
                                        className="p-1.5 rounded-lg hover:bg-white/10 disabled:opacity-20 transition-colors"
                                    >
                                        <ChevronRight size={16} />
                                    </button>
                                </div>
                            )}
                        </div>

                        {loading ? (
                            <div className="flex items-center justify-center py-20">
                                <Loader2 size={32} className="animate-spin text-amber-400" />
                            </div>
                        ) : (
                            <div className="grid gap-3">
                                {cases.map((c, i) => (
                                    <motion.div
                                        key={c.case_id || i}
                                        initial={{ opacity: 0, y: 10 }}
                                        animate={{ opacity: 1, y: 0 }}
                                        transition={{ delay: i * 0.03 }}
                                        onClick={() => loadFullCase(c.case_id)}
                                        className="bg-white/[0.02] hover:bg-white/[0.05] border border-white/5 hover:border-amber-500/20 rounded-xl p-4 cursor-pointer transition-all group"
                                    >
                                        <div className="flex items-start justify-between gap-4">
                                            <div className="flex-1 min-w-0">
                                                <h3 className="font-semibold text-[15px] text-white group-hover:text-amber-300 transition-colors line-clamp-2">
                                                    {c.title || 'Untitled Case'}
                                                </h3>
                                                <div className="flex flex-wrap items-center gap-x-4 gap-y-1 mt-2 text-xs text-white/40">
                                                    {c.decision_date && (
                                                        <span className="flex items-center gap-1">
                                                            <Calendar size={11} /> {c.decision_date}
                                                        </span>
                                                    )}
                                                    {c.judges && (
                                                        <span className="flex items-center gap-1 truncate max-w-[200px]">
                                                            <User size={11} /> {c.judges}
                                                        </span>
                                                    )}
                                                    {c.citation && (
                                                        <span className="flex items-center gap-1">
                                                            <BookOpen size={11} /> {c.citation}
                                                        </span>
                                                    )}
                                                    {c.case_type && (
                                                        <span className="px-1.5 py-0.5 bg-white/5 rounded text-[10px] font-medium">
                                                            {c.case_type}
                                                        </span>
                                                    )}
                                                </div>
                                                {c.description && (
                                                    <p className="text-xs text-white/30 mt-2 line-clamp-2">
                                                        {c.description}
                                                    </p>
                                                )}
                                            </div>
                                            {c.year && (
                                                <span className="shrink-0 text-sm font-mono text-amber-400/60 bg-amber-500/5 px-2 py-0.5 rounded">
                                                    {c.year}
                                                </span>
                                            )}
                                        </div>
                                        {(c.acts || c.sections) && (
                                            <div className="flex flex-wrap gap-1.5 mt-3">
                                                {c.acts && c.acts.split(', ').slice(0, 3).map((act, j) => (
                                                    <span key={j} className="text-[10px] px-2 py-0.5 bg-blue-500/10 text-blue-300 rounded-full border border-blue-500/10">
                                                        {act}
                                                    </span>
                                                ))}
                                                {c.sections && c.sections.split(', ').slice(0, 4).map((sec, j) => (
                                                    <span key={j} className="text-[10px] px-2 py-0.5 bg-emerald-500/10 text-emerald-300 rounded-full border border-emerald-500/10">
                                                        §{sec}
                                                    </span>
                                                ))}
                                            </div>
                                        )}
                                    </motion.div>
                                ))}
                            </div>
                        )}

                        {/* Bottom Pagination */}
                        {totalPages > 1 && (
                            <div className="flex items-center justify-center gap-2 mt-6 pb-8">
                                <button
                                    onClick={() => setPage(0)}
                                    disabled={page === 0}
                                    className="px-3 py-1.5 text-xs rounded-lg bg-white/5 hover:bg-white/10 disabled:opacity-20 transition-colors"
                                >
                                    First
                                </button>
                                <button
                                    onClick={() => setPage(p => Math.max(0, p - 1))}
                                    disabled={page === 0}
                                    className="p-2 rounded-lg hover:bg-white/10 disabled:opacity-20 transition-colors"
                                >
                                    <ChevronLeft size={16} />
                                </button>
                                <span className="text-sm text-white/50 px-3">
                                    {page + 1} / {totalPages}
                                </span>
                                <button
                                    onClick={() => setPage(p => Math.min(totalPages - 1, p + 1))}
                                    disabled={page >= totalPages - 1}
                                    className="p-2 rounded-lg hover:bg-white/10 disabled:opacity-20 transition-colors"
                                >
                                    <ChevronRight size={16} />
                                </button>
                                <button
                                    onClick={() => setPage(totalPages - 1)}
                                    disabled={page >= totalPages - 1}
                                    className="px-3 py-1.5 text-xs rounded-lg bg-white/5 hover:bg-white/10 disabled:opacity-20 transition-colors"
                                >
                                    Last
                                </button>
                            </div>
                        )}
                    </>
                )}
            </div>

            {/* Case Detail Modal */}
            <AnimatePresence>
                {selectedCase && (
                    <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-start justify-center pt-10 px-4 overflow-y-auto"
                        onClick={() => setSelectedCase(null)}
                    >
                        <motion.div
                            initial={{ opacity: 0, y: 30, scale: 0.95 }}
                            animate={{ opacity: 1, y: 0, scale: 1 }}
                            exit={{ opacity: 0, y: 30, scale: 0.95 }}
                            transition={{ type: 'spring', damping: 25, stiffness: 300 }}
                            className="bg-[#12121a] border border-white/10 rounded-2xl max-w-3xl w-full mb-10 shadow-2xl"
                            onClick={(e) => e.stopPropagation()}
                        >
                            {/* Modal Header */}
                            <div className="border-b border-white/5 p-5 flex items-start justify-between">
                                <div className="flex-1 pr-4">
                                    <h2 className="text-lg font-bold text-white leading-snug">
                                        {selectedCase.title}
                                    </h2>
                                    <div className="flex flex-wrap gap-2 mt-2">
                                        {selectedCase.citation && (
                                            <span className="text-xs bg-amber-500/10 text-amber-300 px-2 py-0.5 rounded-full">
                                                {selectedCase.citation}
                                            </span>
                                        )}
                                        {selectedCase.case_type && (
                                            <span className="text-xs bg-white/5 text-white/60 px-2 py-0.5 rounded-full">
                                                {selectedCase.case_type}
                                            </span>
                                        )}
                                    </div>
                                </div>
                                <button
                                    onClick={() => setSelectedCase(null)}
                                    className="p-2 rounded-lg hover:bg-white/10 text-white/40 hover:text-white transition-colors shrink-0"
                                >
                                    <X size={20} />
                                </button>
                            </div>

                            {/* Modal Body */}
                            <div className="p-5 space-y-4 max-h-[70vh] overflow-y-auto custom-scrollbar">
                                {/* Case Metadata */}
                                <div className="grid grid-cols-2 gap-3">
                                    {selectedCase.petitioner && (
                                        <div className="bg-white/[0.03] rounded-lg p-3">
                                            <div className="text-[10px] text-white/30 uppercase tracking-wider mb-1">Petitioner</div>
                                            <div className="text-sm text-white">{selectedCase.petitioner}</div>
                                        </div>
                                    )}
                                    {selectedCase.respondent && (
                                        <div className="bg-white/[0.03] rounded-lg p-3">
                                            <div className="text-[10px] text-white/30 uppercase tracking-wider mb-1">Respondent</div>
                                            <div className="text-sm text-white">{selectedCase.respondent}</div>
                                        </div>
                                    )}
                                    {selectedCase.judges && (
                                        <div className="bg-white/[0.03] rounded-lg p-3">
                                            <div className="text-[10px] text-white/30 uppercase tracking-wider mb-1">Judges</div>
                                            <div className="text-sm text-white">{selectedCase.judges}</div>
                                        </div>
                                    )}
                                    {selectedCase.decision_date && (
                                        <div className="bg-white/[0.03] rounded-lg p-3">
                                            <div className="text-[10px] text-white/30 uppercase tracking-wider mb-1">Decision Date</div>
                                            <div className="text-sm text-white">{selectedCase.decision_date}</div>
                                        </div>
                                    )}
                                    {selectedCase.disposal_nature && (
                                        <div className="bg-white/[0.03] rounded-lg p-3">
                                            <div className="text-[10px] text-white/30 uppercase tracking-wider mb-1">Disposal</div>
                                            <div className="text-sm text-white">{selectedCase.disposal_nature}</div>
                                        </div>
                                    )}
                                    {selectedCase.court && (
                                        <div className="bg-white/[0.03] rounded-lg p-3">
                                            <div className="text-[10px] text-white/30 uppercase tracking-wider mb-1">Court</div>
                                            <div className="text-sm text-white">{selectedCase.court}</div>
                                        </div>
                                    )}
                                </div>

                                {/* Acts & Sections */}
                                {(selectedCase.acts || selectedCase.sections) && (
                                    <div className="bg-white/[0.03] rounded-lg p-3">
                                        <div className="text-[10px] text-white/30 uppercase tracking-wider mb-2">Laws Referenced</div>
                                        <div className="flex flex-wrap gap-1.5">
                                            {selectedCase.acts && selectedCase.acts.split(', ').map((act, i) => (
                                                <span key={i} className="text-xs px-2 py-0.5 bg-blue-500/10 text-blue-300 rounded-full border border-blue-500/10">
                                                    {act}
                                                </span>
                                            ))}
                                            {selectedCase.sections && selectedCase.sections.split(', ').map((sec, i) => (
                                                <span key={i} className="text-xs px-2 py-0.5 bg-emerald-500/10 text-emerald-300 rounded-full border border-emerald-500/10">
                                                    Section {sec}
                                                </span>
                                            ))}
                                        </div>
                                    </div>
                                )}

                                {/* Description */}
                                {selectedCase.description && (
                                    <div>
                                        <div className="text-[10px] text-white/30 uppercase tracking-wider mb-2">Case Summary</div>
                                        <div className="text-sm text-white/70 leading-relaxed whitespace-pre-wrap bg-white/[0.02] rounded-lg p-4 border border-white/5">
                                            {selectedCase.description}
                                        </div>
                                    </div>
                                )}

                                {/* Case ID */}
                                <div className="text-xs text-white/20 pt-2 border-t border-white/5">
                                    Case ID: {selectedCase.case_id} • Source: AWS S3 Indian Supreme Court Judgments Dataset
                                </div>
                            </div>
                        </motion.div>
                    </motion.div>
                )}
            </AnimatePresence>
        </motion.div>
    )
}
