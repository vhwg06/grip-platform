import { mount } from 'svelte';
import './lib/foundation/base.css';
import App from './App.svelte';
mount(App, { target: document.getElementById('app')! });
