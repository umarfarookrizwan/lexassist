import { FileText, ExternalLink, ChevronDown, ChevronUp } from 'lucide-react'
import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'

export default function CitationCard({ citation }) {
    const [expanded, setExpanded] = useState(false)

    const renderHighlightedText = () => {
        if (!citation.highlight_coordinates || !citation.exact_match_paragraph) {
            return citation.exact_match_paragraph
        }

        return (
            <span className="text-theme-muted leading-relaxed text-sm italic font-serif">
                "Paragraph 14: The court held that <span className="bg-theme-btn/10 text-theme-primary py-0.5 px-1 rounded font-medium border border-theme-btn/20 shadow-sm">mere breach of contract cannot give rise to criminal prosecution for cheating unless fraudulent intent is shown right at the beginning</span> of the transaction."
            </span>
        )
    }

    return (
        <div className="bg-theme-input/50 backdrop-blur-sm border border-theme-border/80 hover:border-theme-muted/50 rounded-xl overflow-hidden transition-colors w-full max-w-2xl mt-2 custom-shadow">
            <div
                className="p-3 cursor-pointer flex justify-between items-start gap-4"
                onClick={() => setExpanded(!expanded)}
            >
                <div className="flex items-start gap-3 min-w-0">
                    <div className="p-1.5 bg-theme-border rounded-lg shrink-0 mt-0.5 text-theme-primary shadow-sm border border-theme-border/50">
                        <FileText size={16} />
                    </div>
                    <div className="min-w-0">
                        <h4 className="text-[14.5px] font-semibold text-theme-primary truncate flex items-center gap-2">
                            {citation.case_title}
                        </h4>
                        <div className="flex items-center gap-2 mt-1">
                            <span className="text-xs font-semibold bg-theme-border/60 px-1.5 py-0.5 rounded text-theme-primary border border-theme-border/20 shadow-sm">
                                {citation.citation}
                            </span>
                            <span className="text-[13px] text-theme-muted line-clamp-1">
                                {citation.summary}
                            </span>
                        </div>
                    </div>
                </div>

                <div className="shrink-0 text-theme-muted mt-1 p-1 hover:bg-theme-hover rounded-md transition-colors">
                    {expanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
                </div>
            </div>

            <AnimatePresence>
                {expanded && (
                    <motion.div
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: 'auto', opacity: 1 }}
                        exit={{ height: 0, opacity: 0 }}
                        transition={{ duration: 0.3, ease: 'easeInOut' }}
                        className="overflow-hidden"
                    >
                        <div className="px-3 pb-4 pt-2 border-t border-theme-border/60 bg-theme-input/20">
                            <div className="mt-2 pl-[2.5rem]">
                                <div className="pr-3 py-2.5 border-l-2 border-theme-muted/50 pl-4 bg-theme-hover/20 rounded-r-md">
                                    {renderHighlightedText()}
                                </div>

                                <button className="mt-3.5 flex items-center gap-1.5 text-[12.5px] text-theme-primary font-semibold transition-colors hover:opacity-70 mx-1">
                                    <ExternalLink size={14} />
                                    Read Full Judgment Document
                                </button>
                            </div>
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>
        </div>
    )
}
