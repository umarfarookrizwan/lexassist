import { useState, useRef, useEffect } from 'react'
import { Plus, Mic, MicOff, Send, Loader2, FileText, Image as ImageIcon, X } from 'lucide-react'
import { motion, AnimatePresence } from 'framer-motion'
import API_BASE_URL from '../api_config'

// ===== Backend Extraction Pipeline (Unified for PDF & Images) =====
// Sends the heavily guarded authenticated request to FastAPI
async function extractTextFromBackend(file) {
    const token = localStorage.getItem("token") || ""
    const formData = new FormData()
    formData.append("file", file)

    const response = await fetch(`${API_BASE_URL}/upload-and-extract`, {
        method: "POST",
        headers: { 'Authorization': `Bearer ${token}` },
        body: formData,
    })

    if (!response.ok) {
        throw new Error(`Server returned ${response.status}`)
    }

    const data = await response.json()
    return data.extracted_text || ''
}

export default function InputArea({ onSend, onDocumentUpload }) {
    const [text, setText] = useState('')
    const [isUploading, setIsUploading] = useState(false)
    const [isRecording, setIsRecording] = useState(false)
    const [showUploadMenu, setShowUploadMenu] = useState(false)
    const [attachedFile, setAttachedFile] = useState(null) // { name, extractedText, type, charCount }
    const [uploadError, setUploadError] = useState(null)
    const textareaRef = useRef(null)
    const docInputRef = useRef(null)
    const imgInputRef = useRef(null)
    const recognitionRef = useRef(null)
    const menuRef = useRef(null)

    useEffect(() => {
        if (textareaRef.current) {
            textareaRef.current.style.height = 'auto'
            textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 200)}px`
        }
    }, [text])

    // Close upload menu when clicking outside
    useEffect(() => {
        const handleClickOutside = (e) => {
            if (menuRef.current && !menuRef.current.contains(e.target)) {
                setShowUploadMenu(false)
            }
        }
        if (showUploadMenu) {
            document.addEventListener('mousedown', handleClickOutside)
        }
        return () => document.removeEventListener('mousedown', handleClickOutside)
    }, [showUploadMenu])

    // Mount browser's native Web Speech API (Dictation)
    useEffect(() => {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (SpeechRecognition) {
            recognitionRef.current = new SpeechRecognition();
            recognitionRef.current.continuous = true;
            recognitionRef.current.interimResults = true;

            recognitionRef.current.onresult = (event) => {
                let currentTranscript = '';
                for (let i = event.resultIndex; i < event.results.length; i++) {
                    const transcriptPart = event.results[i][0].transcript;
                    if (event.results[i].isFinal) {
                        currentTranscript += transcriptPart;
                    }
                }

                if (currentTranscript) {
                    // Append the newly spoken words to whatever is already in the typed box
                    setText(prev => (prev + " " + currentTranscript).trim());
                }
            };

            recognitionRef.current.onerror = (event) => {
                console.error("Speech recognition error", event.error);
                setIsRecording(false);
            };

            recognitionRef.current.onend = () => {
                // If it stops automatically, accurately update the UI state
                setIsRecording(false);
            };
        }
    }, []);

    const toggleRecording = () => {
        if (isRecording) {
            recognitionRef.current?.stop();
            setIsRecording(false);
        } else {
            if (!recognitionRef.current) {
                alert("Voice dictation is not supported in this browser. Please try Chrome or Edge.");
                return;
            }
            // Add a leading space to separating previous manual typing from incoming speech
            setText(prev => prev.length > 0 && !prev.endsWith(' ') ? prev + ' ' : prev);
            recognitionRef.current.start();
            setIsRecording(true);
        }
    }

    const handleKeyDown = (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault()
            handleSend()
        }
    }

    const handleSend = () => {
        if (text.trim()) {
            onSend(text, false, attachedFile?.extractedText || null)
            setText('')
            setAttachedFile(null)
            setUploadError(null)
        }
    }

    // ===== THE CORE: ChatGPT/Gemini-style File Processing =====
    const handleFileUpload = async (e) => {
        const file = e.target.files[0];
        if (!file) return;

        const isImage = file.type.startsWith("image/");
        const isPdf = file.type === "application/pdf";

        if (!isImage && !isPdf) {
            alert("Please upload a valid PDF or Image document.");
            return;
        }

        setIsUploading(true);
        setUploadError(null);

        try {
            let extractedText = '';

            // ============================================
            // Unified Backend Extraction (PDFs & Images)
            // Relies on PyPDF2 & Tesseract in FastAPI 
            // ============================================
            console.log(`🚀 Sending ${file.name} to LexAssist Backend for extraction...`);
            extractedText = await extractTextFromBackend(file);
            console.log(`✅ Backend extraction successful: ${extractedText.length} chars`);

            if (!extractedText || extractedText.length < 10) {
                setUploadError(`Could not extract readable text from "${file.name}". Try a clearer file.`);
                setIsUploading(false);
                e.target.value = null;
                return;
            }

            // Store extracted text and create a local blob URL for the UI Preview window
            const docInfo = {
                name: file.name,
                extractedText: extractedText,
                type: isImage ? 'image' : 'document',
                charCount: extractedText.length,
                url: URL.createObjectURL(file), // Provide the URL for the Sidebar Preview!
            };
            setAttachedFile(docInfo);

            if (onDocumentUpload) onDocumentUpload(docInfo);

            // Auto-populate a helpful prompt like ChatGPT does
            if (!text.trim()) {
                setText('Analyze the extracted text from this document');
            }

        } catch (error) {
            console.error("File processing error:", error);
            setUploadError(`Failed to process "${file.name}": ${error.message}`);
        } finally {
            setIsUploading(false);
            e.target.value = null; // Reset input
        }
    }

    const handlePaste = (e) => {
        // Intercept clipboard paste events
        if (e.clipboardData && e.clipboardData.files && e.clipboardData.files.length > 0) {
            const pastedFile = e.clipboardData.files[0];
            
            // Only intercept valid images or pdfs
            if (pastedFile.type.startsWith("image/") || pastedFile.type === "application/pdf") {
                e.preventDefault(); // Stop the default text paste
                
                // Create a synthetic event matching what handleFileUpload expects
                const syntheticEvent = {
                    target: { files: [pastedFile], value: null }
                };
                
                handleFileUpload(syntheticEvent);
            }
        }
    }

    const removeAttachment = () => {
        setAttachedFile(null);
        setUploadError(null);
    }
    
    return (
        <div className="relative bg-theme-input border border-theme-border/50 shadow-sm rounded-3xl flex flex-col items-stretch transition-colors mx-auto w-full group/input">
            {/* Attached File Chip — ChatGPT style */}
            <AnimatePresence>
                {attachedFile && (
                    <motion.div
                        initial={{ opacity: 0, height: 0 }}
                        animate={{ opacity: 1, height: 'auto' }}
                        exit={{ opacity: 0, height: 0 }}
                        className="flex items-center gap-2 px-4 pt-3 pb-1"
                    >
                        <div className="flex items-center gap-2 bg-theme-hover/60 border border-theme-border/40 rounded-lg px-3 py-2 text-[13px] text-theme-primary">
                            {attachedFile.type === 'image' ? (
                                <ImageIcon size={16} className="text-green-400 shrink-0" />
                            ) : (
                                <FileText size={16} className="text-blue-400 shrink-0" />
                            )}
                            <span className="font-medium truncate max-w-[200px]">{attachedFile.name}</span>
                            <span className="text-theme-muted text-[11px]">({attachedFile.charCount.toLocaleString()} chars extracted)</span>
                            <button
                                onClick={removeAttachment}
                                className="ml-1 text-theme-muted hover:text-red-400 transition-colors"
                                title="Remove attachment"
                            >
                                <X size={14} strokeWidth={2.5} />
                            </button>
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>

            {/* Upload Error Display */}
            <AnimatePresence>
                {uploadError && (
                    <motion.div
                        initial={{ opacity: 0, height: 0 }}
                        animate={{ opacity: 1, height: 'auto' }}
                        exit={{ opacity: 0, height: 0 }}
                        className="px-4 pt-2 pb-1"
                    >
                        <div className="flex items-center gap-2 text-red-400 text-[12px] bg-red-400/10 border border-red-400/20 rounded-lg px-3 py-2">
                            <span>⚠️ {uploadError}</span>
                            <button onClick={() => setUploadError(null)} className="ml-auto hover:text-red-300">
                                <X size={12} />
                            </button>
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>

            <div className="flex items-end p-2 w-full">
                {/* Hidden File Inputs */}
                <input
                    type="file"
                    accept=".pdf"
                    className="hidden"
                    ref={docInputRef}
                    onChange={handleFileUpload}
                />
                <input
                    type="file"
                    accept="image/png,image/jpeg,image/jpg,image/webp"
                    className="hidden"
                    ref={imgInputRef}
                    onChange={handleFileUpload}
                />

                {/* + Button with Popup Menu */}
                <div className="relative" ref={menuRef}>
                    <motion.button
                        whileHover={{ scale: 1.05 }}
                        whileTap={{ scale: 0.95 }}
                        onClick={() => setShowUploadMenu(prev => !prev)}
                        disabled={isUploading}
                        className={`p-2 ml-1 mb-0.5 rounded-full text-theme-muted hover:text-theme-primary transition-colors shrink-0 flex items-center justify-center h-9 w-9 ${isUploading ? 'opacity-50 cursor-not-allowed' : 'hover:bg-theme-hover'}`}
                        title="Upload Document or Image"
                    >
                        {isUploading ? (
                            <Loader2 size={20} className="animate-spin text-theme-primary" />
                        ) : (
                            <Plus size={22} strokeWidth={2.5} className={`opacity-90 transition-transform duration-200 ${showUploadMenu ? 'rotate-45' : ''}`} />
                        )}
                    </motion.button>

                    {/* Upload Options Popup */}
                    <AnimatePresence>
                        {showUploadMenu && (
                            <motion.div
                                initial={{ opacity: 0, scale: 0.95, y: 10 }}
                                animate={{ opacity: 1, scale: 1, y: 0 }}
                                exit={{ opacity: 0, scale: 0.95, y: 10 }}
                                transition={{ duration: 0.15 }}
                                className="absolute bottom-full left-0 mb-2 w-52 bg-theme-sidebar border border-theme-border/60 rounded-xl shadow-xl overflow-hidden z-50"
                            >
                                <button
                                    onClick={() => {
                                        docInputRef.current?.click()
                                        setShowUploadMenu(false)
                                    }}
                                    className="w-full flex items-center gap-3 px-4 py-3 text-[14px] text-theme-primary hover:bg-theme-hover transition-colors"
                                >
                                    <FileText size={18} className="text-blue-400" />
                                    <div className="text-left">
                                        <div className="font-medium">Upload Document</div>
                                        <div className="text-[11px] text-theme-muted">PDF files</div>
                                    </div>
                                </button>
                                <div className="border-t border-theme-border/30" />
                                <button
                                    onClick={() => {
                                        imgInputRef.current?.click()
                                        setShowUploadMenu(false)
                                    }}
                                    className="w-full flex items-center gap-3 px-4 py-3 text-[14px] text-theme-primary hover:bg-theme-hover transition-colors"
                                >
                                    <ImageIcon size={18} className="text-green-400" />
                                    <div className="text-left">
                                        <div className="font-medium">Upload Image</div>
                                        <div className="text-[11px] text-theme-muted">PNG, JPG, JPEG</div>
                                    </div>
                                </button>
                            </motion.div>
                        )}
                    </AnimatePresence>
                </div>

                <textarea
                    ref={textareaRef}
                    value={text}
                    onChange={(e) => setText(e.target.value)}
                    onKeyDown={handleKeyDown}
                    onPaste={handlePaste}
                    placeholder={isUploading ? "Processing file..." : "Send a message to LexAssist..."}
                    className="flex-1 max-h-[200px] min-h-[32px] py-2.5 px-3 bg-transparent text-theme-primary placeholder:text-theme-muted resize-none outline-none overflow-y-auto leading-relaxed text-[15.5px]"
                    rows={1}
                    disabled={isUploading}
                />

                <div className="flex items-center gap-2 pr-1 mb-1 shrink-0">
                    <motion.button
                        whileHover={{ scale: 1.1 }}
                        whileTap={{ scale: 0.9 }}
                        onClick={toggleRecording}
                        className={`p-1.5 rounded-full transition-all flex items-center justify-center h-8 w-8 
                            ${isRecording
                                ? 'bg-red-500/10 text-red-500 hover:bg-red-500/20 shadow-inner animate-pulse'
                                : 'text-theme-muted hover:text-theme-primary hover:bg-theme-hover'}`}
                        title={isRecording ? "Stop Recording" : "Voice Dictation"}
                    >
                        {isRecording ? <MicOff size={18} strokeWidth={2.5} /> : <Mic size={18} strokeWidth={2.5} />}
                    </motion.button>

                    <motion.button
                        whileHover={{ scale: 1.1 }}
                        whileTap={{ scale: 0.9 }}
                        onClick={handleSend}
                        disabled={!text.trim() || isUploading}
                        className={`p-1.5 rounded-full transition-all flex items-center justify-center h-8 w-8 ${text.trim() && !isUploading
                            ? 'bg-theme-btn text-theme-inverted hover:bg-theme-btn-hover shadow-md'
                            : 'bg-theme-border/40 text-theme-primary cursor-not-allowed hidden md:flex opacity-50'
                            }`}
                    >
                        <Send size={15} className={`ml-[2px] ${!text.trim() && "opacity-60"}`} strokeWidth={2.5} />
                    </motion.button>
                </div>
            </div>
        </div>
    )
}
