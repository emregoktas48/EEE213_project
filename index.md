---
title: RC charging and LoRa signal strength
channel: home
---

<section class="panel hero" id="top">
<div class="hero-text">
<h1>One capacitor, one radio link</h1>
<p class="lede">Two problems, one workflow. First, the voltage of a charging capacitor, solved step by step with Euler and RK4. Then, the signal strength of a LoRa radio link, learned from 1008 field measurements.</p>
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
<p><b>Problem.</b> Predict the mean received signal strength (RSSI, dBm) of a 869.4 MHz LoRa link from distance, spreading factor, bandwidth and transmit power. The data are 1008 measured configurations from an open CC BY 4.0 field-test dataset.</p>
<p><b>Method.</b> I compared a dummy baseline, a linear log-distance path-loss model, k-NN and a random forest. Each model is in a scikit-learn pipeline with 5-fold cross-validated hyperparameters, and the test set was used once.</p>
<p><b>Result.</b> The random forest reached a test MAE of <strong>0.645 dB</strong> against 6.831 dB for the dummy (CV MAE 0.816 ± 0.065 dB). The linear model gives a path-loss exponent of 1.76.</p>
<p><b>Limitation.</b> At a distance the model has not seen, its error rises to 3.467 dB, worse than the linear model (2.797 dB).</p>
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
<h2>Data and model: predicting LoRa signal strength</h2>
<div class="reveal">
<p>An open field test (CC BY 4.0) sent about 100 packets for each radio setting of a 869.4 MHz LoRa link on a straight road. After removing lost packets and averaging, there are <b>1008 configurations</b>: 16 distances from 6.25 to 100 m, each with 63 combinations of spreading factor, bandwidth and transmit power.</p>
<p>The task: predict the mean received signal strength (RSSI, dBm) from those four settings. Error measure: mean absolute error (MAE) in dB.</p>
<p class="fine">3D view: mean RSSI (dBm) against distance (m) and transmit power (TP, dBm), one dot per configuration. RSSI falls with distance and rises with transmit power; the spreading factor (SF, shade) changes it little.</p>
</div>
</div>
<div class="scope split-scope" data-viz="cloud" data-src="figures/data/lora_configs.json" data-ch="2" data-title="1008 configurations" aria-label="Mean RSSI of 1008 LoRa configurations against distance and transmit power, drawn in 3D"></div>
</div>
<div class="panel">
<h3>Signal strength against distance</h3>
<figure class="chart" data-chart="lora-lines" data-src="figures/data/lora_story.json">
<figcaption>Mean RSSI (dBm) against distance (m, log scale) for each transmit power, averaged over the other settings. RSSI falls with distance and rises with power. The dip at 56.25 m appears at all three powers, a sign of a day- or site-specific effect.</figcaption>
</figure>
</div>
<div class="panel">
<h3>Four models</h3>
<div class="cells four reveal">
<div class="cell"><h4>Dummy</h4><figure class="diagram" data-diagram="m-dummy"></figure><p>Always predicts the mean. Every other model has to beat it.</p></div>
<div class="cell"><h4>Linear path loss</h4><figure class="diagram" data-diagram="m-linear"></figure><p>A straight line in \(\log_{10} d\): the textbook radio formula.</p></div>
<div class="cell"><h4>k-nearest neighbours</h4><figure class="diagram" data-diagram="m-knn"></figure><p>Averages the most similar measured settings.</p></div>
<div class="cell"><h4>Random forest</h4><figure class="diagram" data-diagram="m-forest"></figure><p>Averages many decision trees, each a set of steps.</p></div>
</div>
<div class="model-notes reveal">
<div class="formula">\[ \text{RSSI} = A - 10\,n\,\log_{10} d \]</div>
<p>The fitted path-loss exponent is \(n = 1.76\). Each model's settings were chosen by 5-fold cross-validation on 806 training rows; the 202 test rows were used once, at the end. The small drawings are sketches, not the data.</p>
</div>
</div>
<div class="panel">
<h3>Test error of the four models</h3>
<figure class="chart" data-chart="lora-mae" data-src="figures/data/lora_story.json">
<figcaption>Test MAE (dB) of the four models on the 202 test configurations. The random forest has the smallest error, 0.645 dB, against 2.058 dB for k-NN, 2.431 dB for the linear model and 6.831 dB for the dummy.</figcaption>
</figure>
</div>
<div class="panel center">
<div class="result reveal">
<div>
<p class="result-label">Random forest, test MAE</p>
<p class="result-value">0.645 dB</p>
<p>90.6 % lower than the dummy, which always predicts the mean.</p>
</div>
<div>
<table class="readings">
<tr><th scope="row">Dummy, test MAE</th><td><b>6.831</b> dB</td></tr>
<tr><th scope="row">Random forest, cross-validated MAE</th><td><b>0.816 ± 0.065</b> dB</td></tr>
<tr><th scope="row">Random forest, test RMSE</th><td><b>0.960</b> dB</td></tr>
</table>
</div>
</div>
</div>
<div class="panel">
<div class="limitation reveal">
<h3>Limitation</h3>
<p>The forest is only this good at distances it has already seen. When a whole distance is held out, its error rises to <b>3.467 dB</b>, worse than the simple linear model (<b>2.797 dB</b>). For a new distance, the physical model is the safer choice.</p>
</div>
<figure class="chart" data-chart="lora-unseen" data-src="figures/data/lora_story.json">
<figcaption>MAE (dB) at measured distances (test set) and at a held-out distance (leave-one-distance-out cross-validation), for the three non-trivial models. The random forest is best at measured distances (0.645 dB) but worst at a held-out distance (3.467 dB).</figcaption>
</figure>
</div>
</section>

<section class="panel closing center" id="details">
<h2>More detail</h2>
<p>Every number on this page is printed by the scripts in the repository: <code>python code/numerical.py</code> and <code>python code/model.py</code>.</p>
<ul class="pagelist">
<li><a href="numerical.html">Numerical problem in full: derivation, step-size table, verification</a></li>
<li><a href="model.html">Data and model in full: data card, EDA, results table, diagnostics</a></li>
<li><a href="presentation.html">Presentation: video and slides</a></li>
<li><a href="code.html">Code, sources and AI-use statement</a></li>
</ul>
</section>
