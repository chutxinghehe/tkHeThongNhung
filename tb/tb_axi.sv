`timescale 1ns/1ps
module tb_axi;
 reg clk=0; always #10 clk=~clk;
 reg resetn=0;
 reg [11:0] awaddr=0,araddr=0; reg [31:0] wdata=0; reg [3:0] wstrb=0;
 reg awvalid=0,wvalid=0,bready=0,arvalid=0,rready=0;
 wire awready,wready,bvalid,arready,rvalid; wire [1:0] bresp,rresp; wire [31:0] rdata;
 minmax_ip dut(clk,resetn,awaddr,3'b0,awvalid,awready,wdata,wstrb,wvalid,wready,bresp,bvalid,bready,araddr,3'b0,arvalid,arready,rdata,rresp,rvalid,rready);
 integer checks=0,writes=0,reads=0;
 task automatic reset_bus;
 begin
  @(negedge clk); resetn=0; awvalid=0;wvalid=0;arvalid=0;bready=0;rready=0;
  repeat(3) @(negedge clk); resetn=1; repeat(2) @(negedge clk);
  if(bvalid || rvalid || dut.live_count) $fatal(1,"reset pending");
 end endtask
 task automatic send_aw(input [11:0] addr,input integer delay_cycles);
 begin
  repeat(delay_cycles) @(negedge clk);
  @(negedge clk); awaddr=addr; awvalid=1;
  do @(posedge clk); while(!awready);
  @(negedge clk); awvalid=0;
 end endtask
 task automatic send_w(input [31:0] data,input [3:0] strb,input integer delay_cycles);
 begin
  repeat(delay_cycles) @(negedge clk);
  @(negedge clk); wdata=data;wstrb=strb;wvalid=1;
  do @(posedge clk); while(!wready);
  @(negedge clk); wvalid=0;
 end endtask
 task automatic wr(input [11:0] addr,input [31:0] data,input [3:0] strb,input integer ad,input integer wd,input integer stall,input [1:0] expected);
 reg [31:0] c; integer j;
 begin
  fork send_aw(addr,ad); send_w(data,strb,wd); join
  while(!bvalid) @(negedge clk);
  c=dut.live_count;
  for(j=0;j<stall;j=j+1) begin
   @(negedge clk);
   if(!bvalid || bresp!==expected || dut.live_count!==c) $fatal(1,"B backpressure / duplicate sample");
  end
  if(bresp!==expected) $fatal(1,"BRESP addr %h got %h expected %h",addr,bresp,expected);
  bready=1; @(negedge clk); bready=0; writes=writes+1;
 end endtask
 task automatic rd(input [11:0] addr,input integer stall,input [31:0] expected,input [1:0] resp);
 integer j; reg [31:0] saved;
 begin
  @(negedge clk); araddr=addr;arvalid=1;
  do @(posedge clk); while(!arready);
  @(negedge clk);arvalid=0;
  while(!rvalid) @(negedge clk);
  saved=rdata;
  for(j=0;j<stall;j=j+1) begin
   @(negedge clk); if(!rvalid || rdata!==saved || rresp!==resp) $fatal(1,"R unstable");
  end
  if(rdata!==expected || rresp!==resp) $fatal(1,"READ addr=%h got=%h expected=%h resp=%h",addr,rdata,expected,rresp);
  rready=1; @(negedge clk);rready=0;reads=reads+1; checks=checks+1;
 end endtask
 task automatic snapcheck(input [31:0] mn,input [31:0] mx,input [63:0] sum,input [31:0] count);
 begin
  wr('h00,2,15,0,0,1,0);
  rd('h10,1,mn,0);rd('h14,0,mx,0);rd('h18,3,sum[31:0],0);rd('h1c,0,sum[63:32],0);rd('h20,2,count,0);
  rd('h24,0,(count!=0),0);
 end endtask
 integer f,rc,k,j; reg [31:0] x,em,ex,en; reg [63:0] es; reg restart;
 integer ac,wc,bc; integer seed=51; reg [31:0] dummy;
 initial begin #10000000; $fatal(1,"AXI_TIMEOUT"); end
 initial begin
  dummy=$urandom(seed);
  reset_bus();snapcheck(0,0,0,0);rd('h04,0,0,0);rd('h28,0,'h4d4d0100,0);
  // AW only and W only must survive independently, then be flushed by reset.
  send_aw('h08,0); repeat(4) @(negedge clk); if(bvalid || dut.live_count) $fatal(1,"AW alone");
  reset_bus();send_w(999,15,0);repeat(4) @(negedge clk);if(bvalid || dut.live_count) $fatal(1,"W alone");
  reset_bus();wr('h08,999,15,0,0,0,0); // Reset a stalled read response and then a stalled B response.
  @(negedge clk);arvalid=1;araddr='h04;@(negedge clk);arvalid=0;
  if(!rvalid) $fatal(1,"read response");reset_bus();
  fork send_aw('h08,0);send_w(999,15,0);join
  while(!bvalid) @(negedge clk);reset_bus();
  f=$fopen("../../tb/vectors.txt","r");
  if(!f) f=$fopen("D:/ChutXinh/vvd/thietKeHTN_cuoiKy/tb/vectors.txt","r");
  if(!f) $fatal(1,"vector missing");k=0;
  while(!$feof(f)) begin
   rc=$fscanf(f,"%h %h %h %h %h %h\n",restart,x,em,ex,es,en);if(rc!=6) $fatal(1,"parse");
   if(restart)wr('h00,1,15,0,0,0,0);
   wr('h08,x,15,$urandom_range(0,4),$urandom_range(0,4),$urandom_range(0,5),0);
   snapcheck(em,ex,es,en);k=k+1;
   if(k==5) $display("AXI example MIN=5 MAX=30 SUM=73 COUNT=5 PASS");
  end
  $fclose(f);
  // All sixteen byte masks, including zero no-op and partial sample rejection.
  for(j=0;j<16;j=j+1) begin
   wr('h00,1,15,0,0,0,0);
   wr('h08,'h12345678,j,2,0,4,(j==0 || j==15)?0:2);
   if(j==15) snapcheck('h12345678,'h12345678,'h12345678,1); else snapcheck(0,0,0,0);
  end
  wr('h00,1,15,0,0,0,0);wr('h08,10,15,0,3,0,0);
  wr('h00,1,14,0,0,0,0);snapcheck(10,10,10,1); // byte 0 masked, clear must not occur
  wr('h00,2,1,0,0,0,0);wr('h08,20,15,3,0,0,0);
  // Snapshot remains frozen while the live accumulator receives another sample.
  rd('h18,4,10,0);rd('h1c,0,0,0);rd('h20,0,1,0);snapcheck(10,20,30,2);
  wr('h10,1,15,0,0,0,2);wr('h09,1,15,0,0,0,2);wr('h108,1,15,0,0,0,2);
  rd('h08,0,0,2);rd('h11,0,0,2);rd('h110,0,0,2);snapcheck(10,20,30,2);
  wr('h00,3,15,0,0,0,0);snapcheck(0,0,0,0); // clear wins over snapshot
  wr('h08,32'hffffffff,15,0,0,0,0);wr('h00,2,15,0,0,0,0);
  rd('h18,3,32'hffffffff,0);wr('h08,1,15,0,4,4,0);
  rd('h1c,2,0,0);rd('h20,0,1,0); // carry in live SUM must not tear snapshot
  snapcheck(1,32'hffffffff,64'h100000000,2);
  wr('h00,1,15,0,0,0,0);
  // Read and write channels active concurrently; identity register is immutable.
  fork wr('h08,42,15,0,3,8,0);rd('h28,10,'h4d4d0100,0);join
  snapcheck(42,42,42,1);
  fork wr('h00,1,15,4,4,0,0);rd('h04,20,1,0);join
  rd('h04,0,0,0);
  // Sustained VALID: count handshakes, not cycles at VALID=1.
  wr('h00,1,15,0,0,0,0);
  ac=0;wc=0;bc=0;
  @(negedge clk);awaddr='h08;wdata=7;wstrb=15;awvalid=1;wvalid=1;bready=1;
  while(bc<20) begin
   @(posedge clk);
   if(awvalid&&awready) ac=ac+1;
   if(wvalid&&wready) wc=wc+1;
   if(bvalid&&bready) bc=bc+1;
   @(negedge clk);if(ac==20)awvalid=0;if(wc==20)wvalid=0;
  end
  bready=0;snapcheck(7,7,140,20);
  reset_bus();wr('h08,0,15,0,0,0,0);snapcheck(0,0,0,1);
  $display("AXI_PASS python_vectors=%0d reads=%0d writes=%0d checks=%0d sustained_handshakes=20",k,reads,writes,checks);
  $finish;
 end
endmodule
