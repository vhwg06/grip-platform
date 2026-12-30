import {writable} from 'svelte/store';
import type {AuthContinuationNotice} from './auth-continuation';
export const authContinuationNotice=writable<AuthContinuationNotice|null>(null);
