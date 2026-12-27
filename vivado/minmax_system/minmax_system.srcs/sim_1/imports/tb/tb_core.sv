`timescale 1ns/1ps
module tb_core;
 reg clk=0; always #10 clk=~clk;
 reg resetn=0, clear=0, sample_valid=0;
 reg [31:0] sample_data=0;
 wire [31:0] mn,mx,n; wire [63:0] s; wire valid,so,co;
 minmax_core dut(clk,resetn,clear,sample_valid,sample_data,mn,mx,s,n,valid,so,co);
 reg small_valid=0,small_clear=0; reg [7:0] small_data=0;
 wire [7:0] smn,smx; wire [11:0] ss; wire [3:0] sn; wire sv,sso,sco;
 minmax_core #(.DATA_WIDTH(8),.SUM_WIDTH(12),.COUNT_WIDTH(4)) small_dut(
 clk,resetn,small_clear,small_valid,small_data,smn,smx,ss,sn,sv,sso,sco);
 integer f,rc,k=0,j; reg [31:0] x,em,ex,en; reg [63:0] es; reg restart;
 initial begin #2000000; $fatal(1,"CORE_TIMEOUT"); end
 initial begin
  repeat(3) @(negedge clk); resetn=1;
  @(negedge clk);
  if ({mn,mx,s,n,valid,so,co} !== 0) $fatal(1,"RESET");
  f=$fopen("../../tb/vectors.txt","r");
  if(!f) f=$fopen("D:/ChutXinh/vvd/thietKeHTN_cuoiKy/tb/vectors.txt","r");
  if(!f) $fatal(1,"vector missing");
  while(!$feof(f)) begin
   rc=$fscanf(f,"%h %h %h %h %h %h\n",restart,x,em,ex,es,en);
   if(rc!=6) $fatal(1,"vector parse");
   if(restart) begin clear=1;@(negedge clk);clear=0;end
   sample_data=x; sample_valid=1; @(negedge clk);
   if(mn!==em || mx!==ex || s!==es || n!==en || !valid || so || co) $fatal(1,"CORE vector %0d",k);
   if(k<5) $display("#%0d x=%0d | MIN=%0d (exp %0d) MAX=%0d (exp %0d) SUM=%0d (exp %0d) COUNT=%0d (exp %0d) -> MATCH",
                     k, x, mn, em, mx, ex, s, es, n, en);
   k=k+1;
   if(k==5) $display("CORE example MIN=%0d MAX=%0d SUM=%0d COUNT=%0d",mn,mx,s,n);
   sample_valid=0; @(negedge clk);
   if(n!==en || s!==es) $fatal(1,"idle changed");
  end
  $fclose(f);
  clear=1; sample_valid=1; sample_data=99; @(negedge clk); clear=0; sample_valid=0;
  if(valid || n || s) $fatal(1,"clear priority");
  sample_valid=1; sample_data=32'hffffffff; @(negedge clk); sample_valid=0;
  if(mn!==32'hffffffff || mx!==32'hffffffff || s!==64'hffffffff || n!=1) $fatal(1,"first after clear");
  // Simulation-only state seeding reaches the real 64/32-bit wrap boundary.
  dut.sum_value=64'hfffffffffffffffe; dut.count_value=32'hffffffff;
  sample_data=3; sample_valid=1; @(negedge clk); sample_valid=0;
  if(s!==1 || n!==0 || !so || !co || !valid) $fatal(1,"full-width wrap");
  sample_data=5; sample_valid=1; @(negedge clk); sample_valid=0;
  if(mn!==3 || mx!==32'hffffffff || s!==6 || n!==1 || !so || !co) $fatal(1,"post wrap valid");
  small_valid=1; small_data=255;
  for(j=1;j<=33;j=j+1) begin
   @(negedge clk);
   if(ss!==((j*255)&4095) || sn!==(j&15) || smn!==255 || smx!==255 || !sv || (sso !== (j>=17)) || (sco !== (j>=16))) $fatal(1,"reduced-width overflow %0d",j);
  end
  small_valid=0; resetn=0; @(negedge clk);
  if(valid || so || co || sv || sso || sco || n || s) $fatal(1,"reset flags");
  $display("CORE_PASS python_vectors=%0d reduced_overflow_samples=33 full_width_seeded_wrap=PASS",k);
  $finish;
 end
endmodule
