(function () {
  const panel = document.querySelector('[data-sulafa-call]');
  if (!panel) return;

  const orbit = document.getElementById('sulafa-orbit');
  const dialog = orbit ? document.getElementById('madar-call-card') : null;
  const view = dialog || panel;
  const status = view.querySelector('[data-call-status]');
  const startButton = view.querySelector('[data-call-start]');
  const endButton = view.querySelector('[data-call-end]');
  const audioButton = view.querySelector('[data-call-audio]');
  const agentWave = view.querySelector('[data-wave-agent]');
  const localWave = view.querySelector('[data-wave-local]');
  const avatar = view.querySelector('[data-madar-avatar]');
  const controls = view.querySelector('[data-call-controls]');
  const microphoneButton = view.querySelector('[data-call-mute]');
  const speakerButton = view.querySelector('[data-call-speaker]');
  const closeButton = view.querySelector('[data-call-close]');
  const chip = view.querySelector('[data-call-chip]');
  const duration = view.querySelector('[data-call-duration]');
  const recap = view.querySelector('[data-call-recap]');
  const thanks = view.querySelector('[data-call-thanks]');
  const retry = view.querySelector('[data-call-retry]');
  const defaultChip = chip?.textContent;
  const faces = [orbit, avatar].filter(Boolean);
  if (audioButton) audioButton.textContent = panel.dataset.audio;
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  let call;
  let sdk;
  let docked;

  function loadSdk() {
    if (window.LivekitClient) return Promise.resolve(window.LivekitClient);
    if (!sdk) {
      sdk = new Promise((resolve, reject) => {
        const script = document.createElement('script');
        script.src = '/call/sdk.js';
        script.onload = () => window.LivekitClient ? resolve(window.LivekitClient) : reject();
        script.onerror = reject;
        document.head.append(script);
      }).catch(error => {
        sdk = undefined;
        throw error;
      });
    }
    return sdk;
  }

  function show(state, elapsed) {
    const ended = state === 'ended';
    status.textContent = panel.dataset[state];
    for (const face of faces) {
      face.classList.toggle('is-connecting', state === 'connecting');
      face.classList.toggle('is-listening', state === 'live');
    }
    if (controls) {
      view.dataset.state = state;
      closeButton?.setAttribute('aria-label', state === 'live' ? closeButton.dataset.minimizeLabel : closeButton.dataset.closeLabel);
      controls.hidden = !call;
      if (chip) chip.textContent = ended ? panel.dataset.ended : defaultChip;
      if (duration) {
        duration.hidden = elapsed === undefined;
        if (elapsed !== undefined) duration.textContent = Math.floor(elapsed / 60) + ':' + String(elapsed % 60).padStart(2, '0');
      }
      if (recap) recap.hidden = !ended;
      microphoneButton.disabled = state !== 'live';
      speakerButton.disabled = state !== 'live';
      if (state !== 'live') {
        microphoneButton.setAttribute('aria-pressed', 'false');
        speakerButton.setAttribute('aria-pressed', 'false');
      }
    }
    if (orbit) labelOrbit();
    startButton.hidden = Boolean(call) || (ended && Boolean(recap));
    endButton.hidden = !call;
    if (state !== 'live') audioButton.hidden = true;
  }

  function labelOrbit() {
    if (docked) {
      orbit.removeAttribute('aria-pressed');
      orbit.setAttribute('aria-label', panel.dataset.restoreLabel);
    } else {
      orbit.setAttribute('aria-pressed', String(Boolean(call)));
      orbit.setAttribute('aria-label', call ? panel.dataset.restoreCallLabel : panel.dataset.callLabel);
    }
  }

  function showSpeakers(agent, local) {
    if (call?.speechFrame) cancelAnimationFrame(call.speechFrame);
    for (const face of faces) {
      face.classList.toggle('is-speaking', Boolean(agent));
      face.style.removeProperty('--voice-level');
    }
    for (const [wave, speaker] of [[agentWave, agent], [localWave, local]]) {
      wave?.classList.toggle('is-active', Boolean(speaker));
      wave?.style.removeProperty('--voice-level');
    }
    if ((!agent && !local) || reducedMotion.matches) return;
    const current = call;
    function drawVoice() {
      if (call !== current || reducedMotion.matches) return;
      const agentLevel = Math.min(1, (agent?.audioLevel || 0) * 2);
      const localLevel = Math.min(1, (local?.audioLevel || 0) * 2);
      if (agent) {
        for (const face of faces) face.style.setProperty('--voice-level', agentLevel);
        agentWave?.style.setProperty('--voice-level', agentLevel);
      }
      if (local) localWave?.style.setProperty('--voice-level', localLevel);
      current.speechFrame = requestAnimationFrame(drawVoice);
    }
    drawVoice();
  }

  function detachAudio(current, track) {
    const element = current.audioTracks.get(track);
    if (!element) return;
    track.detach(element);
    element.remove();
    current.audioTracks.delete(track);
  }

  function finish(state = 'ended') {
    const current = call;
    showSpeakers();
    call = undefined;
    if (current) {
      current.abort.abort();
      for (const track of current.audioTracks.keys()) detachAudio(current, track);
      current.track?.stop();
      current.room?.disconnect().catch(() => {});
    }
    const elapsed = current?.connectedAt ? Math.floor((Date.now() - current.connectedAt) / 1000) : undefined;
    show(state, elapsed);
    if (state === 'ended' && (!dialog || dialog.open)) thanks?.focus();
  }

  async function start() {
    if (call) return;
    const current = {abort: new AbortController(), audioTracks: new Map()};
    call = current;
    show('connecting');
    let microphone;
    try {
      microphone = navigator.mediaDevices.getUserMedia({audio: {echoCancellation: true, noiseSuppression: true}}).then(stream => {
        const [track] = stream.getAudioTracks();
        if (call !== current) track.stop();
        else current.track = track;
        return track;
      });
    } catch {
      finish('mic');
      return;
    }

    try {
      const [LK, track] = await Promise.all([
        loadSdk(),
        microphone.catch(() => { throw new Error('mic'); }),
      ]);
      if (call !== current) return;

      const params = new URLSearchParams({lang: panel.dataset.lang});
      const pageDomain = location.pathname.match(/^\/site\/([^/]+)\/?$/)?.[1]
        || location.pathname.match(/^\/banks\/(?!weekly\/)[^/]+\/([^/]+)\/?$/)?.[1];
      if (pageDomain) params.set('domain', decodeURIComponent(pageDomain));
      if (!orbit) {
        const requestedDomain = new URLSearchParams(location.search).get('domain');
        if (requestedDomain) params.set('domain', requestedDomain);
        const caller = new URLSearchParams(location.hash.slice(1));
        for (const key of ['n', 'c']) {
          if (caller.get(key)) params.set(key, caller.get(key));
        }
      }
      const response = await fetch('/api/voice/token?' + params, {
        method: 'POST',
        signal: current.abort.signal,
      });
      if (!response.ok) throw new Error('token');
      const token = await response.json();
      if (call !== current) return;

      const room = new LK.Room();
      current.room = room;
      room.on(LK.RoomEvent.Disconnected, () => {
        if (call === current) finish('ended');
      });
      room.on(LK.RoomEvent.ParticipantDisconnected, participant => {
        if (call === current && participant.identity === current.agentIdentity) finish('ended');
      });
      room.on(LK.RoomEvent.ActiveSpeakersChanged, participants => {
        if (call === current) {
          showSpeakers(
            participants.find(participant => participant.isAgent && participant.identity === current.agentIdentity),
            participants.find(participant => participant === room.localParticipant),
          );
        }
      });
      function showAudioControl() {
        if (call !== current) return;
        audioButton.hidden = room.canPlaybackAudio;
      }
      room.on(LK.RoomEvent.TrackSubscribed, (track, publication, participant) => {
        if (call !== current || !participant.isAgent || track.kind !== LK.Track.Kind.Audio || current.audioTracks.size) return;
        if (current.agentIdentity && current.agentIdentity !== participant.identity) return;
        current.agentIdentity = participant.identity;
        const element = document.createElement('audio');
        element.autoplay = true;
        element.muted = Boolean(current.speakerMuted);
        element.setAttribute('playsinline', '');
        element.hidden = true;
        current.audioTracks.set(track, element);
        document.body.append(element);
        track.attach(element);
      });
      room.on(LK.RoomEvent.TrackUnsubscribed, track => detachAudio(current, track));
      room.on(LK.RoomEvent.AudioPlaybackStatusChanged, showAudioControl);
      await room.connect(token.server_url || token.serverUrl, token.participant_token || token.participantToken);
      if (call !== current) return;
      await room.localParticipant.publishTrack(track, {source: LK.Track.Source.Microphone});
      if (call !== current) return;
      current.connectedAt = Date.now();
      show('live');
      room.startAudio().then(showAudioControl, showAudioControl);
    } catch (error) {
      if (call === current) finish(error?.message === 'mic' ? 'mic' : 'error');
    }
  }

  closeButton?.addEventListener('click', () => dialog.close());
  dialog?.addEventListener('close', () => {
    if (dialog.open) return;
    if (call && dialog.dataset.state !== 'live') finish();
    if (!call) delete dialog.dataset.state;
  });
  microphoneButton?.addEventListener('click', () => {
    if (!call?.track) return;
    call.track.enabled = !call.track.enabled;
    microphoneButton.setAttribute('aria-pressed', String(!call.track.enabled));
  });
  speakerButton?.addEventListener('click', () => {
    if (!call) return;
    call.speakerMuted = !call.speakerMuted;
    for (const element of call.audioTracks.values()) element.muted = call.speakerMuted;
    speakerButton.setAttribute('aria-pressed', String(call.speakerMuted));
    if (!call.speakerMuted) call.room.startAudio().catch(() => {});
  });
  startButton?.addEventListener('click', start);
  retry?.addEventListener('click', start);
  endButton?.addEventListener('click', () => finish());
  audioButton?.addEventListener('click', () => {
    call?.room?.startAudio().catch(() => {});
  });
  window.addEventListener('pagehide', () => {
    if (call) finish();
  });

  if (!orbit) return;
  const referralBar = document.getElementById('ref-bar');
  if (referralBar && window.ResizeObserver) {
    const updateReferralOffset = () => {
      orbit.style.setProperty('--madar-ref-space', referralBar.offsetHeight + 20 + 'px');
    };
    new ResizeObserver(updateReferralOffset).observe(referralBar);
    updateReferralOffset();
  }
  let pointer;
  let moved = false;
  function place(left, top) {
    const margin = 6;
    orbit.style.left = Math.max(margin, Math.min(left, window.innerWidth - orbit.offsetWidth - margin)) + 'px';
    orbit.style.top = Math.max(margin, Math.min(top, window.innerHeight - orbit.offsetHeight - margin)) + 'px';
    orbit.style.bottom = 'auto';
  }

  function dock(side) {
    const center = orbit.offsetTop + orbit.offsetHeight / 2;
    docked = side;
    orbit.dataset.docked = side;
    positionTab(center);
    labelOrbit();
  }

  function positionTab(center) {
    place(0, center - orbit.offsetHeight / 2);
    orbit.style.left = docked === 'left' ? '0px' : Math.max(0, window.innerWidth - orbit.offsetWidth) + 'px';
  }

  function restore() {
    const center = orbit.offsetTop + orbit.offsetHeight / 2;
    const side = docked;
    docked = undefined;
    delete orbit.dataset.docked;
    place(side === 'left' ? 12 : window.innerWidth - orbit.offsetWidth - 12, center - orbit.offsetHeight / 2);
    labelOrbit();
  }

  orbit.addEventListener('pointerdown', event => {
    if (!event.isPrimary || event.button !== 0) return;
    moved = false;
    if (docked) return;
    const bounds = orbit.getBoundingClientRect();
    pointer = {id: event.pointerId, x: event.clientX, y: event.clientY, left: bounds.left, top: bounds.top};
    orbit.setPointerCapture(event.pointerId);
  });
  orbit.addEventListener('pointermove', event => {
    if (pointer?.id !== event.pointerId) return;
    const dx = event.clientX - pointer.x;
    const dy = event.clientY - pointer.y;
    if (!moved && Math.hypot(dx, dy) < 8) return;
    moved = true;
    orbit.classList.add('is-dragging');
    place(pointer.left + dx, pointer.top + dy);
  });
  orbit.addEventListener('pointerup', event => {
    if (pointer?.id !== event.pointerId || !moved) return;
    const dx = event.clientX - pointer.x;
    const edgeDistance = 16;
    if (dx < -8 && event.clientX <= edgeDistance) {
      dock('left');
    } else if (dx > 8 && event.clientX >= window.innerWidth - edgeDistance) {
      dock('right');
    }
  });
  orbit.addEventListener('lostpointercapture', event => {
    if (pointer?.id !== event.pointerId) return;
    pointer = undefined;
    orbit.classList.remove('is-dragging');
  });
  window.addEventListener('resize', () => {
    if (docked) positionTab(orbit.offsetTop + orbit.offsetHeight / 2);
    else if (orbit.style.top) place(orbit.offsetLeft, orbit.offsetTop);
  });
  orbit.addEventListener('click', event => {
    if (moved && event.detail !== 0) return;
    if (docked) {
      restore();
    } else if (call || dialog?.dataset.state === 'ended') {
      if (!dialog.open) dialog.showModal();
    } else if (!dialog?.showModal) {
      location.assign(orbit.dataset.href);
    } else {
      dialog.showModal();
      start();
    }
  });
})();
