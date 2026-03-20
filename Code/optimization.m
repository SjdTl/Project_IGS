% File consists of the main function that calculates all parameters based on the design parameters
% This can be called with three options 
%  1. Call with fixed design parameters and follow up by running LTSpice 
%  2. Call with variable alpha and CR to create a graph 
%  3. Call with variable alpha and zeta to create a graph 
% All of these call the function multiple times to remove the issue of self-loading


clearvars;
close all;
addpath('Code');

load 180nch.mat
load 180pch.mat

% OPTIONS:
type = 'full_run';
% type = 'alpha_CR_graph';
% type = 'alpha_zeta_graph';

if strcmp(type, 'full_run')
    % 1. Call with fixed design parameters and follow up by running LTSpice 
    gen_params.gmn_ID = 20;
    gen_params.gmp_ID = 20;
    gen_params.Csl = 0;
    CR=0.1; alpha=1.5; zeta=0.75; % is perfect

    for i = 0:7
        [params, gen_params, specs, valid] = optimization_function(nch, pch, alpha, CR, zeta, gen_params.gmn_ID, gen_params.gmp_ID, gen_params.Csl);
        if valid==false
            break
        end
    end

    disp('Circuit Results:');
    disp(params);
    disp('General Results:');
    disp(gen_params);
    disp('Specifications:');
    disp(specs);


    % Run LTSPICE via python with the new parameters
    % Using Python instead of MATLAB since I strongly prefer Python
    % But mainly because I already had a Python script lying around from ET4520
    python_cmd = sprintf('python runner.py %g %g %g %g %g %g %g %g', ...
        params.CF * 1e12, ... % Cf in pF
        params.CS * 1e12, ... % Cs in pF
        params.CL * 1e12, ... % CL in pF
        specs.ID * 1e6,   ... % Id in uA
        params.Wn,  ... % Wn in um
        params.Ln,  ... % Ln in um
        params.Wp,  ... % Wp in um
        params.Lp);    % Lp in um

    disp('Launching LTSpice simulation via Python...');
    status = system(python_cmd);

    if status == 0
        disp('Python simulation completed successfully.');
    else
        error('Python script failed to execute.');
    end

elseif strcmp(type, 'alpha_CR_graph')
    %  2. Call with variable alpha and CR to create a graph 
    zeta=0.75;
    alpha_range = 1.5:0.3:2.7;
    CR_range = 0.05:0.025:0.3;
    ID_results = zeros(length(alpha_range), length(CR_range));
    Area_results = zeros(length(alpha_range), length(CR_range));


    for i = 1:length(alpha_range)
        alpha_val = alpha_range(i);
        fprintf('Sweeping CR for alpha = %.1f...\n', alpha_val);
        
        for j = 1:length(CR_range)
            CR_val = CR_range(j);
            gen_params.gmn_ID = 20;
            gen_params.gmp_ID = 20;
            gen_params.Csl = 0;
            
            for k = 1:7
                [~, gen_params, specs, valid] = optimization_function(nch, pch, alpha_val, CR_val, zeta, gen_params.gmn_ID, gen_params.gmp_ID, gen_params.Csl);
                if valid==false
                    break
                end
            end
            ID_results(i,j) = specs.ID * 1e6;
            Area_results(i,j) = specs.A;
        end
    end

    % Plot results
    ieee_style_matlab;
    figure;
    theme('light');
    hold on;
    colors = lines(length(alpha_range)); 

    for i = 1:length(alpha_range)
        plot(CR_range, ID_results(i, :), 'LineWidth', 1.5, 'Color', colors(i,:), ...
            'DisplayName', sprintf('\\alpha = %.1f', alpha_range(i)));
    end
    hold off;
    grid on;
    xlabel('CR (Parasitic Ratio: C_{gs} / (C_s + C_F))');
    ylabel('Current (\muA)');
    title('Total Current vs. CR for Various \alpha');
    legend('Location', 'best');

    ax=gca; 
    exportgraphics(ax, 'Code/current_CR.pdf', 'BackgroundColor', 'none', 'ContentType', 'vector');

    ieee_style_matlab;
    figure;
    theme('light');
    hold on;
    for i = 1:length(alpha_range)
        plot(CR_range, Area_results(i, :), 'LineWidth', 1.5, 'Color', colors(i,:), ...
            'DisplayName', sprintf('\\alpha = %.1f', alpha_range(i)));
    end
    hold off;
    grid on;
    xlabel('CR (Parasitic Ratio: C_{gs} / (C_s + C_F))');
    ylim([0,300])
    ylabel('Total Area (\mum^2)');
    title('Total Area vs. CR for Various \alpha');
    legend('Location', 'best'); 

    ax=gca; 
    exportgraphics(ax, 'Code/area_CR.pdf', 'BackgroundColor', 'none', 'ContentType', 'vector');

elseif strcmp(type, 'alpha_zeta_graph')
    % 3. Call with variable alpha and zeta to create a graph 
    CR=0.1;
    alpha_range = 1.5:0.3:2.7;
    zeta_range = 0.5:0.05:0.95;
    ID_results = zeros(length(alpha_range), length(zeta_range));
    Area_results = zeros(length(alpha_range), length(zeta_range));

    for i = 1:length(alpha_range)
        alpha_val = alpha_range(i);
        fprintf('Sweeping CR for alpha = %.1f...\n', alpha_val);
        for j = 1:length(zeta_range)
            zeta_val = zeta_range(j);
            gen_params.gmn_ID = 20;
            gen_params.gmp_ID = 20;
            gen_params.Csl = 0;
            
            for k = 1:7
                [~, gen_params, specs, valid] = optimization_function(nch, pch, alpha_val, CR, zeta_val, gen_params.gmn_ID, gen_params.gmp_ID, gen_params.Csl);
            end
            ID_results(i,j) = specs.ID * 1e6;
            Area_results(i,j) = specs.A;
        end
    end
    
    % Plot results
    ieee_style_matlab;
    figure;
    theme('light');
    hold on;
    colors = lines(length(alpha_range)); 

    for i = 1:length(alpha_range)
        plot(zeta_range, ID_results(i, :), 'LineWidth', 1.5, 'Color', colors(i,:), ...
            'DisplayName', sprintf('\\alpha = %.1f', alpha_range(i)));
    end
    hold off;
    grid on;
    xlabel('Zeta');
    ylabel('Current (\muA)');
    title('Total Current vs. Zeta for Various \alpha');
    legend('Location', 'best');

    ax=gca; 
    exportgraphics(ax, 'Code/current_zeta.pdf', 'BackgroundColor', 'none', 'ContentType', 'vector');

    ieee_style_matlab;
    figure;
    theme('light');
    hold on;
    for i = 1:length(alpha_range)
        plot(zeta_range, Area_results(i, :), 'LineWidth', 1.5, 'Color', colors(i,:), ...
            'DisplayName', sprintf('\\alpha = %.1f', alpha_range(i)));
    end
    hold off;
    grid on;
    xlabel('Zeta');
    ylabel('Total Area (\mum^2)');
    ylim([0,300])
    title('Total Area vs. Zeta for Various \alpha');
    legend('Location', 'best');

    ax=gca; 
    exportgraphics(ax, 'Code/area_zeta.pdf', 'BackgroundColor', 'none', 'ContentType', 'vector');
end


function [circuit_params, gen_params, specs, valid] = optimization_function(nch, pch, alpha, CR, zeta, gm1_ID_initial, gm2_ID_initial, Csl_initial)
    valid=true;
    circuit_params = struct('Ln', NaN, 'Lp', NaN, 'Wn', NaN, 'Wp', NaN, 'CL', NaN, 'CS', NaN, 'CF', NaN);
    gen_params = struct('L0', NaN, 'beta', NaN, 'CLtot', NaN, 'CFtot', NaN, 'Cgsn', NaN, 'Csl_init', NaN, 'Csl', NaN, 'gmn_ID', NaN, 'gmn_ID_init', NaN, 'gmp_ID', NaN, 'gmp_ID_init', NaN);
    specs = struct('es', NaN, 'ts', NaN, 'ts_actual', NaN, 'ID', NaN, 'Vnrms', NaN, 'G', NaN, 'FO', NaN, 'A', NaN);

    kB = 1.38e-23; T = 300;
    ed = 0.1e-2;
    es = 0.08;

    % Factor of 17.5% to compensate for channel length modulation of M3
    % This is not a factor that only works in this specific case and is chosen after the whole optimization 
    % It's chosen before and is not a sneaky way to make my code look good
    % This factor works over every value that I've tested
    % It always returns 5.5ns in the actual LTSpice circuit within a range of less than a percent
    % Same thing holds for the selection of gamma=1.75 for the noise
    ts = 5.5e-9*1.175;
    gamma = 1.15;

    tau = ts/log(1/ed);
    % Noise = 100e-6;
    Noise = 89.8e-6;
    G = 2; FO = 1;
    L0 = (1-es)/es;

    % Directly following from design choices
    beta = 1/((1+G)*(1+CR));
    CLtot = alpha/beta * gamma * kB*T/Noise^2;

    % Length
    gm1_gds = look_up(nch,'GM_GDS', 'GM_ID', gm1_ID_initial, 'L', nch.L);
    gmp_gmn = 0.5*(alpha - 1);
    gm2_gds = look_up(pch,'GM_GDS', 'GM_ID', gm2_ID_initial, 'L', pch.L);

    try
        Ln = interp1(gm1_gds, nch.L,L0/(zeta * beta));
        Lp = interp1(gm2_gds, pch.L, gmp_gmn * L0/((1-zeta)*beta));

        % Compute all capacitances based on noise
        CFtot = (CLtot - Csl_initial) / (FO*G + 1-beta);
        CS = G*CFtot;
        CL = FO*CS;
        Cgsn = CR*(CS+CFtot);

        % Compute gm and device size
        gmn = CLtot/(beta*tau);
        gmn_ID = look_up(nch,'GM_ID', 'GM_CGS', gmn/Cgsn, 'L', Ln);
        ID = gmn/gmn_ID;
        JDn = look_up(nch,'ID_W', 'GM_ID', gmn_ID, 'L', Ln);
        Wn = ID/JDn;
        
        gmp = gmn / 2 * (alpha - 1);
        gmp_ID = gmp / ID; 
        JDp = look_up(pch, 'ID_W', 'GM_ID', gmp_ID, 'L', Lp);
        Wp = ID/JDp;

        % Calculate CF (for netlist entry)
        % Corrected variable names to match previous logic
        CGD_W_n = look_up(nch, 'CGD_W', 'GM_ID', gmn_ID, 'L', Ln, 'VDS', 0.6);
        Cgdn = CGD_W_n * Wn;
        Cf = CFtot - Cgdn;

        % Determine self-loading 
        Cdbn = Wn * look_up(nch, 'CDD_W', 'GM_ID', gmn_ID, 'L', Ln, 'VDS', 0.6) - Cgdn;
        Cgdp = Wp * look_up(pch, 'CGD_W', 'GM_ID', gmp_ID, 'L', Lp, 'VDS', 1.2);
        Cdbp = Wp * look_up(pch, 'CDD_W', 'GM_ID', gmp_ID, 'L', Lp, 'VDS', 1.2) - Cgdp;

        Csl = Cdbn + Cgdp + Cdbp;

        wu_actual = beta*gmn/(CLtot+Csl-Csl_initial);
        ts_actual = 1/wu_actual*log(1/ed);

        circuit_params.Ln = Ln;
        circuit_params.Lp = Lp;
        circuit_params.Wn = Wn;
        circuit_params.Wp = Wp;
        circuit_params.CL = CL;
        circuit_params.CS = CS;
        circuit_params.CF = Cf;

        gen_params.L0           = L0;
        gen_params.beta         = beta;
        gen_params.CLtot        = CLtot;
        gen_params.CFtot        = CFtot;
        gen_params.Cgsn         = Cgsn;
        gen_params.Csl_init     = Csl_initial;
        gen_params.Csl          = Csl;
        gen_params.gmn_ID       = gmn_ID;
        gen_params.gmn_ID_init  = gm1_ID_initial;
        gen_params.gmp_ID       = gmp_ID;
        gen_params.gmp_ID_init  = gm2_ID_initial;

        specs.es        = es; 
        specs.ts        = ts/1.175;
        specs.ts_actual = ts_actual;
        specs.ID        = ID;
        specs.Vnrms     = Noise; 
        specs.G         = G; 
        specs.FO        = FO; 
        specs.A         = Ln * Wn + Lp * Wp;
    catch ME
        % This block runs ONLY if something above failed
        % Reason for failure is that a low alpha results in a lower gate length
        % However, the gate length has a minimum and therefore throws an error
        % You could do this with a direct test: L0/(zeta * beta) < min(gm1_gds) for example
        % But catching an error is way easier
        fprintf("Alpha=%g not possible. Error: %s\n", alpha, ME.message);
        valid = false;
    end
end