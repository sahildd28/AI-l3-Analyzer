import { LightningElement, track } from 'lwc';
import runTest from '@salesforce/apex/AiChatController.runTest';

export default class AiChat extends LightningElement {
    @track messages = [
        { id: 1, role: 'ai', text: 'Hello! How can I assist you today?' }
    ];
    @track userInput = '';
    @track isLoading = false;
    @track error = '';
    lastMessageCount = 0;

    handleInputChange(event) {
        this.userInput = event.target.value;
        event.target.value = '';
    }

    // extract a concise sentence/text from the action (handles string or object)
    extractSentenceFromAction(action) {
        if (!action) return '';
        if (typeof action === 'string') {
            const s = action.trim();
            // return first meaningful line/sentence
            const line = s.split(/\r?\n/).find(l => l.trim().length > 0) || s;
            const m = line.match(/[^.!?]+[.!?]?/);
            return (m && m[0].trim()) || line;
        }
        if (typeof action === 'object') {
            // common string fields to check
            const fields = ['text', 'message', 'prompt', 'query', 'description', 'content', 'body'];
            for (const f of fields) {
                if (action[f] && typeof action[f] === 'string') {
                    const out = this.extractSentenceFromAction(action[f]);
                    if (out) return out;
                }
            }
            // arrays containing strings
            for (const f of Object.keys(action)) {
                const val = action[f];
                if (Array.isArray(val) && val.length && typeof val[0] === 'string') {
                    const out = this.extractSentenceFromAction(val[0]);
                    if (out) return out;
                }
            }
            // fallback: stringify and pick a short sentence
            try {
                const str = JSON.stringify(action);
                const m = str.match(/[^.!?]+[.!?]?/);
                return (m && m[0].trim()) || str;
            } catch (e) {
                return '';
            }
        }
        return '';
    }

    // helper to handle structured JSON payloads sent as user input
    handleStructuredPayload(parsed) {
        if (!parsed) return null;

        // if action is a map/object or string, extract a concise sentence
        const actionVal = parsed.action;
        const sentence = this.extractSentenceFromAction(actionVal);

        // if payload requests clarification about FeedComment replies, respond with a targeted clarifying prompt
        if (sentence && /feedcomment/i.test(sentence)) {
            return `I received your request: "${sentence}". Please clarify the specific issue you're experiencing with FeedComment replies. For example:
- Replies are not visible on the feed
- Replies are saved but notifications are not sent
- Reply formatting or content is incorrect
- You see an error message (please paste it)
Please describe the behavior, the steps to reproduce, and any error details.`;
        }
        // generic handler for other structured actions (use the extracted sentence)
        if (sentence) {
            return `Received action: "${sentence}". Please provide more details about what you expect and any relevant context.`;
        }
        return null;
    }

    
    async handleSend(event) {
        event?.preventDefault?.();
        // clear any previous error
        this.error = '';
        if (this.userInput.trim() === '') return;

        // detect JSON-like structured input first and handle locally
        const possible = this.safeParse(this.userInput);
        const structuredReply = this.handleStructuredPayload(possible);
        if (structuredReply) {
            // add user message and immediate AI clarification (no backend call)
            this.messages = [
                ...this.messages,
                { id: Date.now(), role: 'user', text: this.userInput },
                { id: Date.now() + 1, role: 'ai', text: structuredReply }
            ];
            // clear input and UI
            this.userInput = '';
            const inputEl = this.template.querySelector('.native-input');
            if (inputEl) inputEl.value = '';
            return;
        }

        this.messages = [
            ...this.messages,
            { id: Date.now(), role: 'user', text: this.userInput }
        ];

        // call Apex to forward user's prompt to the backend
        const prompt = this.userInput;
        this.isLoading = true;
        try {
            const result = await runTest({ query: prompt, top_k: 3 });
            let aiText = result.action;
            this.messages = [
                ...this.messages,
                { id: Date.now() + 1, role: 'ai', text: aiText }
            ];
        } catch (err) {
            this.error = err?.body?.message ?? err?.message ?? String(err);
            this.messages = [
                ...this.messages,
                { id: Date.now() + 1, role: 'ai', text: 'Error from AI backend: ' + this.error }
            ];
        } finally {
            this.isLoading = false;
            this.userInput = '';
            const inputEl = this.template.querySelector('.native-input');
            if (inputEl) inputEl.value = '';
        }
    }

    renderedCallback() {
        // scroll chat history to bottom when new messages are added
        const history = this.template.querySelector('.chatgpt-chat-history');
        if (!history) return;
        if (this.messages.length !== this.lastMessageCount) {
            // small timeout to ensure DOM update
            setTimeout(() => {
                history.scrollTop = history.scrollHeight;
            }, 50);
            this.lastMessageCount = this.messages.length;
        }
    }

    safeParse(json) {
        if (typeof json !== 'string') return null;
        const trimmed = json.trim();
        if (!(trimmed.startsWith('{') || trimmed.startsWith('['))) return null;
        try {
            return JSON.parse(trimmed);
        } catch (e) {
            return null;
        }
    }
}
