document.addEventListener('DOMContentLoaded', () => {
    const editor = document.getElementById('editor-canvas');
    const popover = document.getElementById('suggestion-popover');
    const popoverMessage = document.getElementById('popover-message');
    const popoverType = document.getElementById('popover-type');
    const chipsList = document.getElementById('chips-list');
    const popoverClose = document.getElementById('popover-close');
    const statusIndicator = document.getElementById('status-indicator');

    const btnEditor = document.getElementById('btn-editor-view');
    const btnBenchmark = document.getElementById('btn-benchmark-view');
    const editorView = document.getElementById('editor-view');
    const benchmarkView = document.getElementById('benchmark-view');
    const runBenchmarkBtn = document.getElementById('run-benchmark-btn');
    const benchmarkDataset = document.getElementById('benchmark-dataset');
    const autocompleteMenu = document.getElementById('editor-autocomplete');
    const autocompleteResults = document.getElementById('autocomplete-results');

    let debounceTimer = null;
    let activeTargetSpan = null;
    let autocompleteTimer = null;

    function getCaretOffset(root) {
        const selection = window.getSelection();
        if (!selection || selection.rangeCount === 0) return root.innerText.length;

        const range = selection.getRangeAt(0);
        const beforeRange = document.createRange();
        beforeRange.selectNodeContents(root);
        beforeRange.setEnd(range.startContainer, range.startOffset);
        return beforeRange.toString().length;
    }

    function placeCaretAtOffset(root, offset) {
        const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
        let currentOffset = 0;
        let node;

        while ((node = walker.nextNode())) {
            const nextOffset = currentOffset + node.textContent.length;
            if (offset <= nextOffset) {
                const range = document.createRange();
                range.setStart(node, Math.max(0, offset - currentOffset));
                range.collapse(true);

                const selection = window.getSelection();
                selection.removeAllRanges();
                selection.addRange(range);
                return;
            }
            currentOffset = nextOffset;
        }

        const range = document.createRange();
        range.selectNodeContents(root);
        range.collapse(false);
        const selection = window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
    }

    function hideAutocompleteMenu() {
        autocompleteMenu.classList.add('hidden');
        autocompleteResults.innerHTML = '';
    }

    async function fetchAutocomplete(prefix) {
        const trimmed = prefix.trim();
        if (!trimmed || !/^[A-Za-z]+$/.test(trimmed)) {
            hideAutocompleteMenu();
            return;
        }

        try {
            const response = await fetch('/api/autocomplete', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ prefix: trimmed })
            });
            const data = await response.json();
            const completions = (data.completions || []).slice(0, 3);

            if (!completions.length) {
                hideAutocompleteMenu();
                return;
            }

            autocompleteResults.innerHTML = '';
            completions.forEach(item => {
                const chip = document.createElement('button');
                chip.type = 'button';
                chip.className = 'autocomplete-chip';
                chip.textContent = item;
                chip.addEventListener('click', () => {
                    const currentText = editor.innerText;
                    const caretOffset = getCaretOffset(editor);
                    const prefixMatch = /([A-Za-z]+)$/.exec(currentText.slice(0, caretOffset));
                    if (!prefixMatch) {
                        hideAutocompleteMenu();
                        return;
                    }

                    const before = currentText.slice(0, caretOffset - prefixMatch[1].length);
                    const after = currentText.slice(caretOffset);
                    const updatedText = before + item + after;
                    editor.textContent = updatedText;
                    placeCaretAtOffset(editor, (before + item).length);
                    hideAutocompleteMenu();
                    analyzeText();
                });
                autocompleteResults.appendChild(chip);
            });

            autocompleteMenu.classList.remove('hidden');
        } catch (err) {
            console.error('Autocomplete request failed:', err);
            hideAutocompleteMenu();
        }
    }

    function triggerAutocompleteFromEditor() {
        clearTimeout(autocompleteTimer);
        autocompleteTimer = setTimeout(() => {
            const selection = window.getSelection();
            if (!selection || selection.rangeCount === 0) {
                hideAutocompleteMenu();
                return;
            }

            const caretOffset = getCaretOffset(editor);
            const currentText = editor.innerText;
            const prefixMatch = /([A-Za-z]+)$/.exec(currentText.slice(0, caretOffset));
            const prefix = prefixMatch ? prefixMatch[1] : '';
            fetchAutocomplete(prefix);
        }, 500);
    }

    editor.addEventListener('input', () => {
        clearTimeout(debounceTimer);
        debounceTimer = setTimeout(analyzeText, 500);
        triggerAutocompleteFromEditor();
    });
    editor.addEventListener('click', triggerAutocompleteFromEditor);
    editor.addEventListener('focus', triggerAutocompleteFromEditor);

    document.addEventListener('click', (event) => {
        if (!autocompleteMenu.contains(event.target) && event.target !== editor) {
            hideAutocompleteMenu();
        }
    });

    // View Navigation
    btnEditor.addEventListener('click', () => {
        btnEditor.classList.add('active');
        btnBenchmark.classList.remove('active');
        editorView.classList.add('active');
        benchmarkView.classList.remove('active');
    });

    btnBenchmark.addEventListener('click', () => {
        btnBenchmark.classList.add('active');
        btnEditor.classList.remove('active');
        benchmarkView.classList.add('active');
        editorView.classList.remove('active');
    });



    async function analyzeText() {
        const rawText = editor.innerText;
        if (!rawText.trim()) {
            statusIndicator.innerHTML = '<span class="pulse-dot"></span> Ready';
            return;
        }

        try {
            const response = await fetch('/api/check-text', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text: rawText })
            });

            const data = await response.json();
            if (editor.innerText !== rawText) {
                return;
            }
            renderHighlights(rawText, data.matches);
            statusIndicator.innerHTML = '<span class="pulse-dot"></span> Synced';
        } catch (err) {
            console.error('Error checking text:', err);
            statusIndicator.innerHTML = '<span class="pulse-dot" style="background:#ef4444"></span> Error';
        }
    }

    function renderHighlights(fullText, matches) {
        if (!matches || matches.length === 0) {
            return; // Don't replace HTML if no matches to preserve cursor location
        }

        let highlightedHTML = '';
        let lastIdx = 0;

        matches.forEach(match => {
            const start = match.offset;
            const end = match.offset + match.length;
            
            // Append clean text prior to error
            highlightedHTML += escapeHTML(fullText.substring(lastIdx, start));
            
            // Wrap error in marked span
            const cls = match.type === 'grammar' ? 'err-grammar' : 'err-spelling';
            const suggestionsData = encodeURIComponent(JSON.stringify(match.suggestions));
            
            highlightedHTML += `<span class="${cls}" data-msg="${escapeHTML(match.message)}" data-type="${match.type}" data-suggestions="${suggestionsData}">${escapeHTML(fullText.substring(start, end))}</span>`;
            
            lastIdx = end;
        });

        highlightedHTML += escapeHTML(fullText.substring(lastIdx));
        
        const savedSelection = getEditorSelection(editor);
        editor.innerHTML = highlightedHTML;
        restoreEditorSelection(editor, savedSelection);
        bindErrorSpanEvents();
    }

    function getEditorSelection(root) {
        const selection = window.getSelection();
        if (!selection || selection.rangeCount === 0) return null;

        const range = selection.getRangeAt(0);
        if (!root.contains(range.startContainer) || !root.contains(range.endContainer)) return null;

        const getOffset = (node, nodeOffset) => {
            const prefix = document.createRange();
            prefix.selectNodeContents(root);
            prefix.setEnd(node, nodeOffset);
            return prefix.toString().length;
        };

        return {
            start: getOffset(range.startContainer, range.startOffset),
            end: getOffset(range.endContainer, range.endOffset)
        };
    }

    function restoreEditorSelection(root, savedSelection) {
        if (!savedSelection) return;

        const getTextPosition = (offset) => {
            const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
            let remaining = offset;
            let node;

            while ((node = walker.nextNode())) {
                if (remaining <= node.textContent.length) {
                    return { node, offset: remaining };
                }
                remaining -= node.textContent.length;
            }

            return { node: root, offset: root.childNodes.length };
        };

        const start = getTextPosition(savedSelection.start);
        const end = getTextPosition(savedSelection.end);
        const range = document.createRange();
        range.setStart(start.node, start.offset);
        range.setEnd(end.node, end.offset);

        const selection = window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
    }

    function bindErrorSpanEvents() {
        document.querySelectorAll('.err-spelling, .err-grammar').forEach(span => {
            span.addEventListener('click', (e) => {
                e.stopPropagation();
                activeTargetSpan = span;
                
                const rect = span.getBoundingClientRect();
                const type = span.getAttribute('data-type');
                const msg = span.getAttribute('data-msg');
                const suggestions = JSON.parse(decodeURIComponent(span.getAttribute('data-suggestions')));

                popoverType.textContent = type;
                popoverType.className = `popover-badge ${type}`;
                popoverMessage.textContent = msg;

                chipsList.innerHTML = '';
                if (suggestions.length === 0) {
                    chipsList.innerHTML = '<span style="font-size:0.8rem; color:#94a3b8">No suggestions available</span>';
                } else {
                    suggestions.forEach(sug => {
                        const chip = document.createElement('button');
                        chip.type = 'button';
                        chip.className = 'chip';
                        chip.textContent = sug;
                        chip.addEventListener('click', () => applyCorrection(sug));
                        chipsList.appendChild(chip);
                    });
                }

                popover.style.top = `${rect.bottom + window.scrollY + 6}px`;
                popover.style.left = `${rect.left + window.scrollX}px`;
                popover.classList.remove('hidden');
            });
        });
    }

    function applyCorrection(replacement) {
        if (activeTargetSpan) {
            const textNode = document.createTextNode(replacement);
            activeTargetSpan.parentNode.replaceChild(textNode, activeTargetSpan);
            popover.classList.add('hidden');
            activeTargetSpan = null;

            const range = document.createRange();
            range.setStart(textNode, textNode.length);
            range.collapse(true);
            editor.focus();
            const selection = window.getSelection();
            selection.removeAllRanges();
            selection.addRange(range);
            analyzeText();
        }
    }

    popoverClose.addEventListener('click', () => popover.classList.add('hidden'));
    document.addEventListener('click', (e) => {
        if (!popover.contains(e.target)) popover.classList.add('hidden');
    });

    // Benchmark Execution
    function animatePercentage(elementId, percentage) {
        const element = document.getElementById(elementId);
        const duration = 600;
        const startTime = performance.now();

        function updatePercentage(currentTime) {
            const progress = Math.min((currentTime - startTime) / duration, 1);
            element.textContent = `${(percentage * progress).toFixed(1)}%`;

            if (progress < 1) {
                requestAnimationFrame(updatePercentage);
            }
        }

        requestAnimationFrame(updatePercentage);
    }

    runBenchmarkBtn.addEventListener('click', async () => {
        runBenchmarkBtn.disabled = true;
        runBenchmarkBtn.innerText = 'Evaluating...';

        try {
            const res = await fetch('/api/evaluate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ dataset: benchmarkDataset.value })
            });
            const data = await res.json();
            if (!res.ok) {
                throw new Error(data.error || 'Benchmark evaluation failed');
            }

            animatePercentage('val-accuracy', data.accuracy * 100);
            animatePercentage('val-precision', data.precision * 100);
            animatePercentage('val-recall', data.recall * 100);
            animatePercentage('val-f1', data.f1_score * 100);

            document.getElementById('val-dataset').textContent = `${data.benchmark_name} (${data.benchmark_file})`;
            document.getElementById('val-total').textContent = `${data.total_words} (${data.typo_cases} typos / ${data.identity_cases} identity)`;
            document.getElementById('val-tp').textContent = data.true_positives;
            document.getElementById('val-fp').textContent = data.false_positives;
            document.getElementById('val-fn').textContent = data.false_negatives;
            document.getElementById('val-tn').textContent = data.true_negatives;
            document.getElementById('val-identity-fpr').textContent = data.identity_cases === 0
                ? 'N/A (no identity rows)'
                : `${(data.identity_false_positive_rate * 100).toFixed(1)}%`;
            document.getElementById('val-top1').textContent = `${data.correct_top1} (${(data.correction_accuracy_top1 * 100).toFixed(1)}%)`;
            document.getElementById('val-top5').textContent = `${data.correct_top5} (${(data.correction_accuracy_top5 * 100).toFixed(1)}%)`;
            document.getElementById('val-typo-top1').textContent = `${data.typo_top1_hits} / ${data.typo_cases} (${(data.typo_correction_top1 * 100).toFixed(1)}%)`;
            document.getElementById('val-typo-top5').textContent = `${data.typo_top5_hits} / ${data.typo_cases} (${(data.typo_correction_top5 * 100).toFixed(1)}%)`;
            document.getElementById('val-time').textContent = data.execution_time_seconds + 's';
            document.getElementById('benchmark-note').textContent = data.identity_cases === 0
                ? 'This typo-only dataset has no identity rows, so identity false-positive rate is not measurable. Top-1 and top-5 rates use typo rows only.'
                : 'Accuracy, precision, recall, and F1 measure typo detection. Full-dataset correction rates include identity rows; typo-only rates use typo rows only.';

            const contextMetrics = data.context_benchmark;
            document.getElementById('context-val-passed').textContent = `${contextMetrics.true_positives + contextMetrics.true_negatives} / ${contextMetrics.total_cases}`;
            document.getElementById('context-val-tp').textContent = contextMetrics.true_positives;
            document.getElementById('context-val-fn').textContent = contextMetrics.false_negatives;
            document.getElementById('context-val-fp').textContent = contextMetrics.false_positives;
        } catch (err) {
            alert(`Error running benchmark evaluation: ${err.message}`);
        } finally {
            runBenchmarkBtn.disabled = false;
            runBenchmarkBtn.innerText = 'Run Model Evaluation';
        }
    });

    function escapeHTML(str) {
        return str.replace(/[&<>'"]/g, 
            tag => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;' }[tag] || tag)
        );
    }
});