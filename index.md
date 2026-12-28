---
title: RC charging and LoRa signal strength
channel: home
---

<section class="panel hero" id="top">
<div class="hero-text">
<h1>One capacitor, one radio link</h1>
<p class="lede">Two problems, one workflow. First, the voltage of a charging capacitor, solved step by step with Euler and RK4. Then, the power that arrives over a LoRa radio link, in nanowatts, learned from 1008 measured settings.</p>
<p class="hero-links"><a class="ch1" href="#numerical">Numerical problem</a> <a class="ch2" href="#model">Data and model</a></p>
<p class="fine">3D view: capacitor voltage (V) against time (s) and capacitance (µF). A larger capacitor charges more slowly, so the voltage at 0.1 s falls from 3.567 V at 80 µF to 2.827 V at 120 µF.</p>
</div>
<div class="scope hero-scope" data-viz="surface" data-src="figures/data/rc_surface.json" data-ch="1" data-title="RC charging" aria-label="Capacitor voltage against time and capacitance, drawn in 3D"></div>
</section>

<section class="panel abstracts" id="abstracts">
<div class="two-col">
<div class="abstract ch1">
<h2>Abstract — numerical problem</h2>
<p><b>Problem.</b> Find the capacitor voltage of a series RC circuit (\(V_S\) = 5 V, \(R\) = 1 kΩ, \(C\) = 100 µF) at \(t = \tau\) = 0.1 s after it is connected to a DC source.</p>
<p><b>Method.</b> I solved the charging ODE with explicit Euler and classical RK4 at four step sizes.</p>
<p><b>Result.</b> \(v_C\)(0.1 s) = <strong>3.16060 V</strong> (RK4, \(h\) = 0.01 s). This is within 1.7 µV of the exact solution and of <code>solve_ivp</code>, and step halving gives observed orders 1.02 (Euler) and 4.03 (RK4).</p>
<p><b>Limitation.</b> A ±20 % capacitor tolerance moves the answer between 2.827 V and 3.567 V, far more than the numerical error.</p>
</div>
<div class="abstract ch2">
<h2>Abstract — data and model</h2>
<p><b>Problem.</b> Predict the mean received power (in nanowatts, nW) of a 869.4 MHz LoRa radio link from distance, spreading factor, bandwidth and transmit power. The data are 1008 measured configurations from an open CC BY 4.0 field-test dataset.</p>
<p><b>Method.</b> The file stores power on the logarithmic dBm scale. I converted every packet to real power, averaged per configuration, and trained a dummy baseline and five models (linear path loss, k-NN, SVR, random forest, gradient boosting), with settings chosen by 5-fold cross-validation (CV). Errors are mean absolute errors (MAE).</p>
<p><b>Result.</b> The random forest reached a test MAE of <strong>0.949 nW</strong> against 3.501 nW for the dummy (CV MAE 1.677 ± 0.517 nW). Its typical error is 16.2 % of the true power.</p>
<p><b>Limitation.</b> At a distance the model has not seen, its typical error rises to 76.6 %, worse than the linear model (44.0 %). No model is reliable there.</p>
</div>
</div>
</section>

<section class="story ch1" id="numerical">
<div class="panel split">
<div>
<p class="channel-tag">CH1</p>
<h2>Numerical problem: charging a capacitor</h2>
<div class="reveal">
<p>A 5 V source charges an empty 100 µF capacitor through a 1 kΩ resistor. How high is the capacitor voltage after one time constant, \(t = \tau = RC = 0.1\ \text{s}\)?</p>
<p>Kirchhoff's voltage law, with the capacitor current \(i = C\,\dfrac{dv_C}{dt}\), gives one differential equation:</p>
<div class="formula">\[ \frac{dv_C}{dt} = g(t, v_C) = \frac{V_S - v_C}{RC}, \qquad v_C(0) = 0\ \text{V} \]</div>
<p>It has an exact solution, \(v_C(t) = V_S\left(1 - e^{-t/RC}\right)\), which I use only to check the numerical answer.</p>
</div>
</div>
<figure class="diagram circuit" data-diagram="rc-circuit" aria-label="Series circuit: 5 V source, switch, 1 kΩ resistor and 100 µF capacitor. When the switch closes, current flows and the capacitor voltage rises while the current dies away.">
<figcaption>The switch closes at \(t = 0\). The dots are the current \(i\): fast at first, then slower as \(v_C\) rises towards \(V_S\). Shown in slow motion.</figcaption>
</figure>
</div>
<div class="panel">
<h3>The words used here</h3>
<div class="cells four reveal">
<div class="cell"><h4>Time constant \(\tau\)</h4><p>\(\tau = RC\), here 0.1 s. It sets the speed: after one \(\tau\) the capacitor has 63.2 % of the source voltage.</p></div>
<div class="cell"><h4>Step size \(h\)</h4><p>The computer cannot follow a smooth curve, so it jumps forward in time by \(h\) seconds and computes the next voltage from the last one.</p></div>
<div class="cell"><h4>Error</h4><p>The size of the difference between the computed and the exact voltage, in volts. It can be measured here because this circuit has an exact solution.</p></div>
<div class="cell"><h4>Order</h4><p>How fast the error shrinks. If \(h\) is halved, an order 1 method has half the error; an order 4 method has one sixteenth.</p></div>
</div>
<p class="fine">Why solve it numerically if the exact answer is known? Because this shows that the code is right. The same code then works for circuits without an exact formula.</p>
</div>
<div class="panel">
<h3>Two methods</h3>
<div class="cells two reveal">
<div class="cell">
<h4>Explicit Euler</h4>
<p>Follows the slope at the start of the step all the way.</p>
<figure class="diagram" data-diagram="euler-step" aria-label="Sketch: one Euler step follows the starting slope and ends above the exact curve"></figure>
<div class="formula">\[ v_{k+1} = v_k + h\,g(t_k, v_k) \]</div>
</div>
<div class="cell">
<h4>Classical RK4</h4>
<p>Averages four slopes taken inside the step.</p>
<figure class="diagram" data-diagram="rk4-step" aria-label="Sketch: one RK4 step averages four slopes and ends on the exact curve"></figure>
<div class="formula">\[ \begin{aligned} k_1 &= g(t_k,\ v_k) \\ k_2 &= g\!\left(t_k + \tfrac{h}{2},\ v_k + \tfrac{h}{2}k_1\right) \\ k_3 &= g\!\left(t_k + \tfrac{h}{2},\ v_k + \tfrac{h}{2}k_2\right) \\ k_4 &= g(t_k + h,\ v_k + h\,k_3) \\ v_{k+1} &= v_k + \tfrac{h}{6}\left(k_1 + 2k_2 + 2k_3 + k_4\right) \end{aligned} \]</div>
</div>
</div>
<p class="fine">Both sketches show one very large step, \(h = \tau\), so that the difference is visible.</p>
</div>
<div class="panel">
<h3>Euler and RK4 with a large step</h3>
<figure class="chart" data-chart="rc-curve" data-src="figures/data/rc_story.json">
<figcaption>Capacitor voltage \(v_C\) (V) against time \(t\) (s) with \(h = 0.02\) s. The exact curve draws first, then Euler (circles) and RK4 (squares). Euler runs ahead of the curve; RK4 sits on it.</figcaption>
</figure>
</div>
<div class="panel">
<h3>How the error shrinks</h3>
<p class="reveal">Halving the step size \(h\) should halve the Euler error (order 1) and cut the RK4 error by \(2^4 = 16\) (order 4). The measured orders are <b>1.02</b> and <b>4.03</b>.</p>
<figure class="chart" data-chart="rc-error" data-src="figures/data/rc_story.json">
<figcaption>Error in \(v_C\) at \(t = 0.1\) s (V) against step size \(h\) (s), both on log scales, for \(h\) = 0.02, 0.01, 0.005 and 0.0025 s. The Euler error falls with slope 1.02 and the RK4 error with slope 4.03, as expected for orders 1 and 4.</figcaption>
</figure>
</div>
<div class="panel center">
<div class="result reveal">
<div>
<p class="result-label">\(v_C(0.1\ \text{s})\), RK4 with \(h = 0.01\) s</p>
<p class="result-value">3.16060 V</p>
<p>Within 1.7 µV of the exact value \(5\,(1 - e^{-1})\) V and of SciPy's <code>solve_ivp</code>.</p>
</div>
<div>
<table class="readings">
<tr><th scope="row">Exact solution</th><td><b>3.1606027941</b> V</td></tr>
<tr><th scope="row"><code>solve_ivp</code></th><td><b>3.1606027941</b> V</td></tr>
<tr><th scope="row">RK4, \(h\) = 0.01 s</th><td><b>3.16060</b>11279 V</td></tr>
<tr><th scope="row">Euler, \(h\) = 0.01 s</th><td><b>3.</b>25660780 V</td></tr>
</table>
<p class="fine">Bright digits agree with the exact solution.</p>
</div>
</div>
</div>
<div class="panel">
<div class="limitation reveal">
<h3>Limitation</h3>
<p>The model uses the nominal 100 µF. A real electrolytic capacitor has a ±20 % tolerance, which moves the answer between <b>2.827 V</b> and <b>3.567 V</b>: far more than the numerical error.</p>
</div>
<figure class="chart" data-chart="rc-band" data-src="figures/data/rc_story.json">
<figcaption>Exact \(v_C\) (V) against \(t\) (s) for the nominal capacitor (yellow) and for \(C\) between 80 and 120 µF (magenta band). At \(t = 0.1\) s (dashed line) the band spans 2.827 V to 3.567 V.</figcaption>
</figure>
</div>
</section>

<section class="story ch2" id="model">
<div class="panel split">
<div>
<p class="channel-tag">CH2</p>
<h2>Data and model: predicting LoRa received power</h2>
<div class="reveal">
<p>LoRa is a radio technology for sending small messages over long distances with little energy. An open field test (CC BY 4.0) sent about 100 packets for each radio setting of a 869.4 MHz link on a straight road. After removing lost packets and averaging, there are <b>1008 configurations</b>: 16 distances from 6.25 to 100 m, each with 63 combinations of the other settings.</p>
<p>The task: predict how much power reaches the receiver, in <b>nanowatts</b> (1 nW = 10⁻⁹ W), from the settings of the link.</p>
<p class="fine">3D view: received power (nW) against distance (m) and transmit power (mW), one dot per configuration, log scales. Received power falls with distance and rises with transmit power; the spreading factor (SF, shade) changes it little.</p>
</div>
</div>
<div class="scope split-scope" data-viz="cloud" data-src="figures/data/lora_configs.json" data-ch="2" data-title="1008 configurations" aria-label="Mean received power (nW) of 1008 LoRa configurations against distance and transmit power, drawn in 3D"></div>
</div>
<div class="panel">
<h3>The four settings</h3>
<div class="cells four reveal">
<div class="cell"><h4>Distance (m)</h4><p>From transmitter to receiver. The radio wave spreads out, so less power reaches the antenna when it is further away.</p></div>
<div class="cell"><h4>Transmit power (mW)</h4><p>How strongly the packet is sent: 1.58, 15.85 or 100 mW. More power sent means more power received.</p></div>
<div class="cell"><h4>Spreading factor, SF</h4><p>A whole number from 7 to 12. One step up makes each symbol last twice as long, so weaker signals can still be read. It does not add power.</p></div>
<div class="cell"><h4>Bandwidth (kHz)</h4><p>The width of the frequency band: 62.5 to 500 kHz. Wider is faster, but lets in more noise.</p></div>
</div>
<p class="fine">Distance and transmit power act on the signal's strength directly. SF and bandwidth mainly set its speed and how weak it may be, so the model should need them less. The <a href="model.html">model page</a> confirms this: without distance or transmit power the test error rises by 5.169 or 3.468 nW, without SF or bandwidth only by 0.265 or 0.105 nW.</p>
</div>
<div class="panel split">
<div>
<h3>From dBm to real power</h3>
<div class="reveal">
<p>The receiver reports signal strength (RSSI) in <b>dBm</b>, a logarithmic scale relative to 1 mW. Going back to real power uses its definition:</p>
<div class="formula">\[ P\,[\text{mW}] = 10^{\,P[\text{dBm}]/10}, \qquad 1\ \text{mW} = 10^{6}\ \text{nW} \]</div>
<p>Every 10 dB is a factor of 10. The first packet in the file, −67 dBm, is 0.1995 nW.</p>
<p>The order matters: <b>convert first, then average</b>. The mean of −50 and −60 dBm is −55 dBm, or 3.16 nW, but the true mean of 10 nW and 1 nW is 5.50 nW.</p>
</div>
</div>
<div>
<table class="readings">
<tr><th scope="col">In the file</th><th scope="col">Real power</th></tr>
<tr><th scope="row">Sent, 20 dBm</th><td><b>100</b> mW</td></tr>
<tr><th scope="row">Sent, 12 dBm</th><td><b>15.85</b> mW</td></tr>
<tr><th scope="row">Sent, 2 dBm</th><td><b>1.58</b> mW</td></tr>
<tr><th scope="row">Received, −40 dBm</th><td><b>100</b> nW</td></tr>
<tr><th scope="row">Received, −50 dBm</th><td><b>10</b> nW</td></tr>
<tr><th scope="row">Received, −60 dBm</th><td><b>1</b> nW</td></tr>
<tr><th scope="row">Received, −70 dBm</th><td><b>0.1</b> nW</td></tr>
<tr><th scope="row">Received, −80 dBm</th><td><b>0.01</b> nW</td></tr>
</table>
</div>
</div>
<div class="panel">
<h3>Received power against distance</h3>
<figure class="chart" data-chart="lora-lines" data-src="figures/data/lora_story.json">
<figcaption>Mean received power (nW) against distance (m), both on log scales, for each transmit power, averaged over the other settings. Overall it falls with distance and rises with transmit power, but not smoothly. The dip at 56.25 m appears at all three powers and on both days it was measured, so it belongs to the place, not to the day.</figcaption>
</figure>
</div>
<div class="panel">
<h3>A dummy and five models</h3>
<div class="cells six reveal">
<div class="cell"><h4>Dummy</h4><figure class="diagram" data-diagram="m-dummy"></figure><p>Always predicts the same value, the median of the training data. Every other model has to beat it.</p></div>
<div class="cell"><h4>Linear path loss</h4><figure class="diagram" data-diagram="m-linear"></figure><p>The textbook radio formula: power falls as a power of distance. A straight line on log scales.</p></div>
<div class="cell"><h4>k-nearest neighbours</h4><figure class="diagram" data-diagram="m-knn"></figure><p>Averages the most similar measured settings.</p></div>
<div class="cell"><h4>Support vector regression (SVR)</h4><figure class="diagram" data-diagram="m-svr"></figure><p>Fits a smooth curve and ignores errors smaller than a thin tube around it.</p></div>
<div class="cell"><h4>Random forest</h4><figure class="diagram" data-diagram="m-forest"></figure><p>Averages many decision trees, each a set of steps.</p></div>
<div class="cell"><h4>Gradient boosting</h4><figure class="diagram" data-diagram="m-boosting"></figure><p>Adds trees one after another; each corrects the errors left by the ones before.</p></div>
</div>
<div class="model-notes reveal">
<div class="formula">\[ P_\text{rx} = K\, d^{-n} \cdots \]</div>
<p>Here \(d\) is the distance and \(K\) a constant fitted to the data. The fitted exponent is \(n = 1.76\) (free space: 2), so doubling the distance divides the received power by 3.39. All models learn from 806 training rows. <b>Cross-validation</b> picks each model's settings: train on four fifths of those rows, check on the last fifth, five times. The other 202 rows, the <b>test set</b>, were not used for any choice. The drawings are sketches, not the data.</p>
</div>
</div>
<div class="panel">
<h3>Test error of the models</h3>
<figure class="chart" data-chart="lora-mae" data-src="figures/data/lora_story.json">
<figcaption>Test MAE (nW) on the 202 test configurations. MAE, the mean absolute error, is the average distance between prediction and measurement. The random forest (0.949 nW, turquoise) was chosen by its cross-validation error, not by this chart. Gradient boosting scores lower here (0.433 nW); switching to it now would mean choosing with the test set.</figcaption>
</figure>
</div>
<div class="panel center">
<div class="result reveal">
<div>
<p class="result-label">Random forest, test MAE</p>
<p class="result-value">0.949 nW</p>
<p>72.9 % lower than the dummy. The received power itself runs from 0.010 to 206.7 nW, and a few strong signals close to the transmitter cause most of the error.</p>
</div>
<div>
<table class="readings">
<tr><th scope="row">Dummy, test MAE</th><td><b>3.501</b> nW</td></tr>
<tr><th scope="row">Random forest, cross-validated MAE</th><td><b>1.677 ± 0.517</b> nW</td></tr>
<tr><th scope="row">Random forest, mean error up to 25 m</th><td><b>3.874</b> nW</td></tr>
<tr><th scope="row">Random forest, mean error beyond 25 m</th><td><b>0.272</b> nW</td></tr>
<tr><th scope="row">Random forest, typical (median) error</th><td><b>16.2 %</b> of the true power</td></tr>
</table>
</div>
</div>
</div>
<div class="panel">
<div class="limitation reveal">
<h3>Limitation</h3>
<p>The forest is only this good at distances it has already seen. When a whole distance is held out, its typical error rises from 19.3 % to <b>76.6 %</b>; the linear model has <b>44.0 %</b>. The forest memorises the level at each place instead of a general law, and places differ: on the same day, 62.5 m received 5.76 times more power than 56.25 m. No model here is reliable at a new distance.</p>
</div>
<figure class="chart" data-chart="lora-unseen" data-src="figures/data/lora_story.json">
<figcaption>Typical (median) error, % of the true power, in cross-validation: with every distance in training, and with one whole distance held out. The two tree models are best at measured distances but among the worst at a new one.</figcaption>
</figure>
</div>
</section>

<section class="panel closing center" id="details">
<h2>More detail</h2>
<p>Every number on this page is printed by the scripts in the repository: <code>python code/numerical.py</code> and <code>python code/model.py</code>.</p>
<ul class="pagelist">
<li><a href="numerical.html">Numerical problem in full</a><p>The terms, the derivation, one step worked out by hand, the step-size table and three checks of the result.</p></li>
<li><a href="model.html">Data and model in full</a><p>The terms, the conversion from dBm to nanowatts, the data card, all five models in one table, and how to read each diagnostic plot.</p></li>
<li><a href="presentation.html">Presentation</a><p>The video, the order of the final presentation and the Week 10 slides.</p></li>
<li><a href="code.html">Code, sources and AI use</a><p>What each script does, how to run it, the references and the AI-use statement.</p></li>
</ul>
</section>
