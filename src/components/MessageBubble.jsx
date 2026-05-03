import { CheckCircle2, Copy, ThumbsUp, ThumbsDown, RefreshCcw, Volume2, Pencil, Check, X, Download, Trash2 } from 'lucide-react'
import { useState, useEffect, useRef } from 'react'
import CitationCard from './CitationCard'
import { motion } from 'framer-motion'
import { marked } from 'marked'
import html2pdf from 'html2pdf.js'

export default function MessageBubble({ message, onEditMessage, onDeleteMessage }) {
    const isSystem = message.sender === 'system'
    const isAI = message.sender === 'ai'
    const isUser = message.sender === 'user'

    if (isSystem) {
        return (
            <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className="flex w-full justify-center mb-6 px-4"
            >
                <div className="bg-theme-hover/40 text-theme-muted text-[13px] px-5 py-2 rounded-full font-medium">
                    {message.text}
                </div>
            </motion.div>
        )
    }

    const [displayedText, setDisplayedText] = useState(isAI && message.text !== '...' ? '' : message.text)
    const [isTyping, setIsTyping] = useState(false)
    const [copied, setCopied] = useState(false)

    const handleCopy = () => {
        const cleanText = displayedText.replace(/\*\*/g, '')
        navigator.clipboard.writeText(cleanText).then(() => {
            setCopied(true)
            setTimeout(() => setCopied(false), 2000)
        })
    }

    useEffect(() => {
        // Prevent re-animating if it's already '...' or from user
        if (isAI && message.text !== '...') {
            setIsTyping(true)
            let i = 0;

            const timer = setInterval(() => {
                // Determine step size (faster typing like ChatGPT)
                i += 3;
                if (i >= message.text.length) {
                    setDisplayedText(message.text)
                    setIsTyping(false)
                    clearInterval(timer)
                } else {
                    setDisplayedText(message.text.substring(0, i))
                }
            }, 10)

            return () => clearInterval(timer)
        } else {
            setDisplayedText(message.text)
            setIsTyping(false)
        }
    }, [message.text, isAI])

    const handleSpeak = () => {
        if ('speechSynthesis' in window) {
            // Cancel any ongoing speech
            window.speechSynthesis.cancel();

            const utterance = new SpeechSynthesisUtterance(displayedText);

            // Clean up Markdown logic (removing asterisks for clean speech)
            const cleanText = displayedText.replace(/\*\*/g, '');
            utterance.text = cleanText;

            // Try to auto-select language if we detect Hindi or Tamil
            const hasHindi = /[\u0900-\u097F]/.test(cleanText);
            const hasTamil = /[\u0B80-\u0BFF]/.test(cleanText);

            // Fetch voices
            let voices = window.speechSynthesis.getVoices();

            // Note: Speech synthesis voices depend on the OS/Browser. We do our best to match.
            if (hasHindi) {
                utterance.lang = 'hi-IN';
                let voice = voices.find(v => v.lang === 'hi-IN' || v.lang === 'hi');
                if (voice) utterance.voice = voice;
            } else if (hasTamil) {
                utterance.lang = 'ta-IN';
                let voice = voices.find(v => v.lang === 'ta-IN' || v.lang === 'ta' || v.lang.includes('ta'));
                if (voice) utterance.voice = voice;
            } else {
                utterance.lang = 'en-IN'; // Indian English Accent by default
                let voice = voices.find(v => v.lang === 'en-IN');
                if (voice) utterance.voice = voice;
            }

            window.speechSynthesis.speak(utterance);
        } else {
            alert("Sorry, your browser doesn't support text to speech!");
        }
    }

    const handleExportPDF = () => {
        // Create an elegant HTML wrapper for the exported PDF
        const htmlContent = marked.parse(message.text || '');

        const wrapper = document.createElement('div')
        wrapper.innerHTML = `
            <div style="font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; padding: 40px; color: #333; max-width: 800px; margin: 0 auto;">
                <h1 style="color: #1a365d; border-bottom: 2px solid #e2e8f0; padding-bottom: 15px; margin-bottom: 30px; font-size: 28px;">
                    LexAssist Legal Research Report
                </h1>
                <div style="font-size: 14px; color: #4a5568; margin-bottom: 30px;">
                    <strong>Date Generated:</strong> ${new Date().toLocaleDateString(undefined, { year: 'numeric', month: 'long', day: 'numeric', hour: '2-digit', minute: '2-digit' })}<br>
                </div>
                <div style="font-size: 16px; line-height: 1.8; color: #2d3748;">
                    ${htmlContent}
                </div>
                <div style="margin-top: 50px; border-top: 1px solid #e2e8f0; padding-top: 20px; font-size: 12px; color: #718096; text-align: center;">
                    <em>Generated by LexAssist AI. This report is for research purposes and does not constitute formal legal advice.</em>
                </div>
            </div>
        `

        const opt = {
            margin: 0.5,
            filename: `lexassist_report_${Date.now()}.pdf`,
            image: { type: 'jpeg', quality: 0.98 },
            html2canvas: { scale: 2 },
            jsPDF: { unit: 'in', format: 'letter', orientation: 'portrait' }
        };

        html2pdf().set(opt).from(wrapper).save();
    }

    return (
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3 }}
            className={`flex w-full justify-center group mb-6 hover:bg-theme-hover/20 transition-colors`}
        >
            <div className={`flex w-full max-w-3xl gap-4 px-4 py-1`}>

                {/* Avatar */}
                <div className="shrink-0 pt-0.5">
                    {isAI ? (
                        <div className="w-8 h-8 rounded-full border border-theme-border/80 flex items-center justify-center text-theme-primary bg-theme-main shadow-sm">
                            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                                <path fillRule="evenodd" clipRule="evenodd" d="M12 2C6.47715 2 2 6.47715 2 12C2 17.5228 6.47715 22 12 22C17.5228 22 22 17.5228 22 12C22 6.47715 17.5228 2 12 2ZM11.9961 5.07446C13.9168 5.07446 15.656 5.85695 16.9202 7.11477L15.4952 8.52554C14.5959 7.6322 13.3601 7.07446 11.9961 7.07446C9.28424 7.07446 7.08581 9.2729 7.08581 11.9847C7.08581 14.6966 9.28424 16.895 11.9961 16.895C14.183 16.895 16.0366 15.4678 16.6857 13.4847H11.9961V11.4847H18.8252C18.8785 11.8549 18.9056 12.2359 18.9056 12.6253C18.9056 16.4428 15.8136 19.5348 11.9961 19.5348C7.83063 19.5348 4.45331 16.1574 4.45331 11.9919C4.45331 7.82637 7.83063 4.44905 11.9961 4.44905Z" fill="currentColor" />
                            </svg>
                        </div>
                    ) : (
                        <div className="w-8 h-8 rounded-full bg-[#E578AC] flex items-center justify-center text-white font-bold text-xs mt-0.5 shadow-sm border border-theme-border/20">
                            UN
                        </div>
                    )}
                </div>

                {/* Content */}
                <div className="flex flex-col gap-2 min-w-0 w-full pt-1.5 overflow-hidden">
                    {isUser && <UserMessageContent message={message} onEditMessage={onEditMessage} onDeleteMessage={onDeleteMessage} />}

                    {isAI && (
                        <div className="text-[15.5px] leading-relaxed text-theme-primary">
                            {message.text === '...' ? (
                                <div className="flex items-center gap-1.5 py-2">
                                    <motion.span animate={{ opacity: [0.3, 1, 0.3] }} transition={{ duration: 1.2, repeat: Infinity, delay: 0 }} className="w-2 h-2 bg-indigo-400 rounded-full" />
                                    <motion.span animate={{ opacity: [0.3, 1, 0.3] }} transition={{ duration: 1.2, repeat: Infinity, delay: 0.2 }} className="w-2 h-2 bg-purple-400 rounded-full" />
                                    <motion.span animate={{ opacity: [0.3, 1, 0.3] }} transition={{ duration: 1.2, repeat: Infinity, delay: 0.4 }} className="w-2 h-2 bg-pink-400 rounded-full" />
                                    <span className="text-[13px] text-theme-muted ml-2 font-medium">Analyzing...</span>
                                </div>
                            ) : (
                            <>{displayedText.split('\n').map((line, i, arr) => {
                                const isLastLine = i === arr.length - 1;
                                const trimmed = line.trim();

                                // Bullet points
                                if (trimmed.startsWith('- ')) {
                                    return <li key={i} className="ml-5 list-disc pl-1 mb-1.5 marker:text-theme-muted">
                                        <span dangerouslySetInnerHTML={{ __html: trimmed.replace('- ', '').replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>') }} />
                                        {isTyping && isLastLine && <span className="inline-block w-2.5 h-4 ml-1 bg-theme-primary/60 animate-pulse align-middle" />}
                                    </li>
                                }

                                // Numbered list items
                                if (/^\d+\.\s/.test(trimmed)) {
                                    return <div key={i} className="ml-5 mb-1.5 flex gap-2">
                                        <span dangerouslySetInnerHTML={{ __html: trimmed.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>') }} />
                                        {isTyping && isLastLine && <span className="inline-block w-2.5 h-4 ml-1 bg-theme-primary/60 animate-pulse align-middle" />}
                                    </div>
                                }

                                // Empty lines
                                if (trimmed === '') return <div key={i} className="h-3" />

                                // Section headings with emoji (⚖️, 🔨, 📋, 📝, ⚠️)
                                const isLegalSection = /^(\*\*)?(⚖️|🔨|📋|📝|⚠️|🎯)/.test(trimmed);
                                if (isLegalSection) {
                                    return <div key={i} className="text-[17px] font-bold flex items-center gap-2 mb-2 mt-4 pb-1.5 border-b border-theme-border/30">
                                        <span dangerouslySetInnerHTML={{ __html: trimmed.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>') }} />
                                        {isTyping && isLastLine && <span className="inline-block w-2.5 h-4 ml-1 bg-theme-primary/60 animate-pulse align-middle" />}
                                    </div>
                                }

                                // Markdown ### headings
                                if (trimmed.startsWith('### ')) {
                                    return <div key={i} className="text-[15px] font-bold mt-3 mb-1.5">
                                        <span dangerouslySetInnerHTML={{ __html: trimmed.replace('### ', '').replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>') }} />
                                    </div>
                                }
                                if (trimmed.startsWith('## ')) {
                                    return <div key={i} className="text-[16px] font-bold mt-4 mb-2">
                                        <span dangerouslySetInnerHTML={{ __html: trimmed.replace('## ', '').replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>') }} />
                                    </div>
                                }

                                // Final Result
                                if (trimmed.includes('Final Result')) {
                                    return <div key={i} className="text-[18px] font-bold flex items-center gap-2 mb-3 mt-1">
                                        <span className="text-xl">🎯</span> Final Result
                                        {isTyping && isLastLine && <span className="inline-block w-2.5 h-4 ml-1 bg-theme-primary/60 animate-pulse align-middle" />}
                                    </div>
                                }

                                // Regular text with bold support
                                return <div key={i} className="mb-2">
                                    <span dangerouslySetInnerHTML={{ __html: trimmed.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>') }} />
                                    {isTyping && isLastLine && <span className="inline-block w-2.5 h-4 ml-1 bg-theme-primary/60 animate-pulse align-middle" />}
                                </div>
                            })}</>
                            )}
                        </div>
                    )}

                    {/* Toolbar */}
                    {isAI && (
                        <motion.div
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            transition={{ delay: 0.5 }}
                            className="flex items-center gap-2.5 mt-2 opacity-0 group-hover:opacity-100 transition-opacity"
                        >
                            <motion.button
                                whileHover={{ scale: 1.15 }}
                                whileTap={{ scale: 0.95 }}
                                onClick={handleSpeak}
                                className="p-1 rounded-md text-theme-muted hover:text-theme-primary hover:bg-theme-hover transition-colors"
                                title="Read Aloud"
                            >
                                <Volume2 size={16} />
                            </motion.button>
                            <motion.button
                                whileHover={{ scale: 1.15 }}
                                whileTap={{ scale: 0.95 }}
                                onClick={handleCopy}
                                className="p-1 rounded-md text-theme-muted hover:text-theme-primary hover:bg-theme-hover transition-colors"
                                title={copied ? "Copied!" : "Copy to clipboard"}
                            >
                                {copied ? <Check size={16} className="text-green-400" /> : <Copy size={16} />}
                            </motion.button>
                            <motion.button
                                whileHover={{ scale: 1.15 }}
                                whileTap={{ scale: 0.95 }}
                                onClick={handleExportPDF}
                                className="p-1 rounded-md text-theme-muted hover:text-theme-primary hover:bg-theme-hover transition-colors"
                                title="Export to PDF"
                            >
                                <Download size={16} />
                            </motion.button>
                            <motion.button whileHover={{ scale: 1.15 }} whileTap={{ scale: 0.95 }} className="p-1 rounded-md text-theme-muted hover:text-theme-primary hover:bg-theme-hover transition-colors"><ThumbsUp size={16} /></motion.button>
                            <motion.button whileHover={{ scale: 1.15 }} whileTap={{ scale: 0.95 }} className="p-1 rounded-md text-theme-muted hover:text-theme-primary hover:bg-theme-hover transition-colors"><ThumbsDown size={16} /></motion.button>
                            <motion.button whileHover={{ scale: 1.15 }} whileTap={{ scale: 0.95 }} className="p-1 rounded-md text-theme-muted hover:text-theme-primary hover:bg-theme-hover transition-colors"><RefreshCcw size={16} /></motion.button>
                            <motion.button
                                whileHover={{ scale: 1.15 }}
                                whileTap={{ scale: 0.95 }}
                                onClick={() => onDeleteMessage && onDeleteMessage(message.id)}
                                className="p-1 rounded-md text-theme-muted hover:text-red-500 hover:bg-theme-hover transition-colors"
                                title="Delete message"
                            >
                                <Trash2 size={16} />
                            </motion.button>
                        </motion.div>
                    )}

                    {/* Citations block for AI */}
                    {message.citations && message.citations.length > 0 && !isTyping && (
                        <div className="mt-5 space-y-3 animate-fade-in">
                            <div className="flex items-center gap-2 text-theme-muted text-xs font-semibold uppercase tracking-wider">
                                <CheckCircle2 size={14} />
                                <span>Verified Citations</span>
                            </div>
                            <div className="grid grid-cols-1 gap-3">
                                {message.citations.map((cite, idx) => (
                                    <CitationCard key={idx} citation={cite} />
                                ))}
                            </div>
                        </div>
                    )}
                </div>
            </div>
        </motion.div>
    )
}

function UserMessageContent({ message, onEditMessage, onDeleteMessage }) {
    const [isEditing, setIsEditing] = useState(false)
    const [editText, setEditText] = useState(message.text)
    const editRef = useRef(null)

    useEffect(() => {
        if (isEditing && editRef.current) {
            editRef.current.focus()
            // Move cursor to end
            editRef.current.setSelectionRange(editText.length, editText.length)
        }
    }, [isEditing])

    const handleSaveEdit = () => {
        if (editText.trim() && editText !== message.text) {
            onEditMessage(message.id, editText.trim())
        }
        setIsEditing(false)
    }

    const handleCancelEdit = () => {
        setEditText(message.text)
        setIsEditing(false)
    }

    const handleKeyDown = (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault()
            handleSaveEdit()
        }
        if (e.key === 'Escape') {
            handleCancelEdit()
        }
    }

    if (isEditing) {
        return (
            <div className="w-full">
                <textarea
                    ref={editRef}
                    value={editText}
                    onChange={(e) => setEditText(e.target.value)}
                    onKeyDown={handleKeyDown}
                    className="w-full bg-theme-hover/60 text-theme-primary text-[15px] leading-relaxed rounded-xl px-4 py-3 border border-theme-border/60 focus:outline-none focus:ring-2 focus:ring-blue-500/40 resize-none transition-all"
                    rows={Math.min(editText.split('\n').length + 1, 6)}
                />
                <div className="flex items-center gap-2 mt-2">
                    <button
                        onClick={handleSaveEdit}
                        className="flex items-center gap-1.5 px-3 py-1.5 bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold rounded-lg transition-colors"
                    >
                        <Check size={14} /> Save & Submit
                    </button>
                    <button
                        onClick={handleCancelEdit}
                        className="flex items-center gap-1.5 px-3 py-1.5 bg-theme-hover hover:bg-theme-border text-theme-primary text-xs font-semibold rounded-lg transition-colors"
                    >
                        <X size={14} /> Cancel
                    </button>
                </div>
            </div>
        )
    }

    return (
        <div className="relative group/edit">
            {message.hasAttachment && (
                <motion.div 
                    initial={{ opacity: 0, scale: 0.9 }}
                    animate={{ opacity: 1, scale: 1 }}
                    className="flex items-center gap-2 mb-2"
                >
                    <div className="flex items-center gap-2 px-3 py-1.5 bg-gradient-to-r from-blue-500/15 to-indigo-500/10 border border-blue-500/25 rounded-lg">
                        <motion.span
                            animate={{ rotate: [0, -10, 10, 0] }}
                            transition={{ duration: 0.5, delay: 0.2 }}
                            className="text-blue-400"
                        >
                            📎
                        </motion.span>
                        <span className="text-[12px] font-medium text-blue-400/90">Document attached for analysis</span>
                    </div>
                </motion.div>
            )}
            <div className="font-semibold text-[15.5px] leading-relaxed text-theme-primary pr-8">
                {message.text}
            </div>
            <div className="absolute -right-2 top-0 flex items-center gap-0.5 opacity-0 group-hover/edit:opacity-100 transition-all">
                <button
                    onClick={() => setIsEditing(true)}
                    className="p-1.5 rounded-md text-theme-muted hover:text-theme-primary hover:bg-theme-hover transition-colors"
                    title="Edit message"
                >
                    <Pencil size={14} />
                </button>
                <button
                    onClick={() => onDeleteMessage && onDeleteMessage(message.id)}
                    className="p-1.5 rounded-md text-theme-muted hover:text-red-500 hover:bg-theme-hover transition-colors"
                    title="Delete message"
                >
                    <Trash2 size={14} />
                </button>
            </div>
        </div>
    )
}
